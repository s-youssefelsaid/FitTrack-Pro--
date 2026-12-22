from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from ..core.settings import settings
from ..models import SmartRecommendation, User
from ..repositories.goal_repository import GoalRepository
from ..repositories.meal_repository import MealRepository
from ..repositories.recommendation_repository import RecommendationRepository
from ..repositories.routine_repository import FavoriteRepository, RoutineRepository
from ..repositories.workout_repository import WorkoutRepository
from .errors import NotFoundError
from .progress_service import week_bounds


@dataclass
class Suggestion:
    rule_id: str
    message: str
    explanation: str
    goal_id: int | None = None
    routine_id: int | None = None


class SmartRule:
    rule_id = ""

    def evaluate(self, user: User, today: date) -> Suggestion | None:
        raise NotImplementedError


class RoutineForGoalRule(SmartRule):
    rule_id = "SR-01"

    def evaluate(self, user, today):
        goal = (GoalRepository.find_active_of_type(user.user_id, "FREQUENCY")
                or GoalRepository.find_active_of_type(user.user_id, "DURATION"))
        if goal is None or goal.start_date > today:
            return None
        start, _ = week_bounds(today)
        workouts = WorkoutRepository.in_range(user.user_id, start, today)
        target = float(goal.target_value)
        done = len(workouts) if goal.goal_type == "FREQUENCY" else sum(w.duration_minutes for w in workouts)
        if done >= target:
            return None
        routines = RoutineRepository.list_visible(user.user_id)
        if not routines:
            return None
        used = RoutineRepository.last_used(user.user_id)
        preferred = user.preferred_routine_category
        routines.sort(key=lambda r: (r.category != preferred, used.get(r.routine_id) or date.min,
                                     r.title.lower()))
        pick = routines[0]
        unit = "sessions" if goal.goal_type == "FREQUENCY" else "minutes"
        last = used.get(pick.routine_id)
        return Suggestion(self.rule_id,
                          f"You are at {done:g} of {target:g} {unit} this week. Try your routine "
                          f"“{pick.title}”.",
                          f"Goal “{goal.title}”: {done:g} of {target:g} {unit} since {start.isoformat()} "
                          f"(below target). {len(routines)} routine(s) available; “{pick.title}” "
                          f"({pick.category}) was last used {last.isoformat() if last else 'never'}"
                          f"{' and matches your preferred category' if pick.category == preferred else ''}.",
                          goal_id=goal.goal_id, routine_id=pick.routine_id)


class FrequencyDeclineRule(SmartRule):
    rule_id = "SR-02"

    def evaluate(self, user, today):
        cfg = settings()
        current = len(WorkoutRepository.in_range(user.user_id, today - timedelta(days=6), today))
        previous = len(WorkoutRepository.in_range(user.user_id, today - timedelta(days=13),
                                                  today - timedelta(days=7)))
        if previous < cfg.sr02_min_previous or current > previous * cfg.sr02_drop_ratio:
            return None
        return Suggestion(self.rule_id,
                          f"You logged {current} workout(s) in the last 7 days, down from {previous} "
                          f"the week before.",
                          f"Last 7 days: {current}; the 7 days before: {previous}. The rule fires when "
                          f"the earlier count is at least {cfg.sr02_min_previous} and the recent count is "
                          f"at most half of it. Gaps in logging also count as fewer workouts.")


class GoalReviewRule(SmartRule):
    rule_id = "SR-03"

    def evaluate(self, user, today):
        cfg = settings()
        cal = GoalRepository.find_active_of_type(user.user_id, "CALORIES")
        if cal is not None:
            totals = MealRepository.daily_calorie_totals(user.user_id, today - timedelta(days=6), today)
            if len(totals) >= cfg.sr03_min_logged_days:
                avg = sum(totals.values()) / len(totals)
                target = float(cal.target_value)
                if abs(avg - target) > cfg.sr03_calorie_deviation * target:
                    return Suggestion(self.rule_id,
                                      f"Your average of {avg:.0f} kcal is far from your "
                                      f"{target:g} kcal goal. Consider reviewing the goal.",
                                      f"{len(totals)} logged days in the last 7; average {avg:.0f} "
                                      f"kcal vs target {target:g} kcal (more than "
                                      f"{cfg.sr03_calorie_deviation:.0%} apart). This says nothing "
                                      f"about which target is right for you.",
                                      goal_id=cal.goal_id)
        freq = GoalRepository.find_active_of_type(user.user_id, "FREQUENCY")
        if freq is not None and (today - freq.start_date).days > cfg.sr03_goal_age_days:
            sessions = len(WorkoutRepository.in_range(user.user_id, today - timedelta(days=13), today))
            weekly = sessions / 2
            target = float(freq.target_value)
            if weekly < cfg.sr03_frequency_ratio * target:
                return Suggestion(self.rule_id,
                                  f"You average {weekly:g} sessions a week against a goal of "
                                  f"{target:g}. Consider reviewing the goal.",
                                  f"Goal started {freq.start_date.isoformat()} (over "
                                  f"{cfg.sr03_goal_age_days} days ago); {sessions} sessions in the last "
                                  f"14 days = {weekly:g} per week, below "
                                  f"{cfg.sr03_frequency_ratio:.0%} of {target:g}.",
                                  goal_id=freq.goal_id)
        return None


class CategoryMatchRule(SmartRule):
    rule_id = "SR-04"

    def evaluate(self, user, today):
        preferred = user.preferred_routine_category
        if not preferred:
            return None
        favs = FavoriteRepository.routine_ids(user.user_id)
        options = sorted((r for r in RoutineRepository.list_visible(user.user_id)
                          if r.category == preferred and r.routine_id not in favs),
                         key=lambda r: r.title.lower())
        if not options:
            return None
        pick = options[0]
        return Suggestion(self.rule_id,
                          f"“{pick.title}” matches your preferred category ({preferred}).",
                          f"Preferred category in your profile: {preferred}. {len(options)} visible "
                          f"routine(s) in it are not in your favorites; showing the first by title.",
                          routine_id=pick.routine_id)


RULES = [RoutineForGoalRule(), FrequencyDeclineRule(), GoalReviewRule(), CategoryMatchRule()]


class CoachService:
    @staticmethod
    def suggestions(user: User, today: date | None = None, rules=None) -> list:
        today = today or date.today()
        now = datetime.now(UTC).replace(tzinfo=None)
        dismissed = {(r.rule_id, r.routine_id, r.goal_id) for r in RecommendationRepository
                     .dismissed_since(user.user_id, now - timedelta(days=settings().coach_dismiss_days))}
        found = []
        for rule in rules or RULES:
            s = rule.evaluate(user, today)
            if s and (s.rule_id, s.routine_id, s.goal_id) not in dismissed:
                found.append(s)
            if len(found) == settings().coach_max_shown:
                break
        recs = [SmartRecommendation(user_id=user.user_id, rule_id=s.rule_id, message=s.message,
                                    explanation=s.explanation, goal_id=s.goal_id,
                                    routine_id=s.routine_id) for s in found]
        return RecommendationRepository.replace_active(user.user_id, recs)

    @staticmethod
    def dismiss(user: User, rec_id: int) -> None:
        rec = RecommendationRepository.get_owned(rec_id, user.user_id)
        if rec is None:
            raise NotFoundError("Suggestion not found.")
        rec.status = "DISMISSED"
        rec.dismissed_at = datetime.now(UTC).replace(tzinfo=None)
        RecommendationRepository.save()
