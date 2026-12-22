from dataclasses import dataclass
from datetime import date, timedelta

from .. import config as c
from ..models import FitnessGoal, User
from ..repositories.goal_repository import GoalRepository
from ..repositories.meal_repository import MealRepository
from ..repositories.weight_repository import WeightRepository
from ..repositories.workout_repository import WorkoutRepository


@dataclass
class GoalProgress:
    goal: FitnessGoal
    percent: float | None = None
    status: str | None = None
    message: str = ""
    detail: str = ""


def week_bounds(today: date):
    start = today - timedelta(days=today.weekday())
    return start, start + timedelta(days=6)


class ProgressService:
    @staticmethod
    def _status(pct: float, elapsed_share: float) -> str:
        if pct >= 100:
            return "Achieved"
        return "On track" if pct >= elapsed_share * 100 else "Behind"

    @staticmethod
    def _period_share(goal: FitnessGoal, today: date) -> float | None:
        if goal.end_date is None:
            return None
        total = (goal.end_date - goal.start_date).days + 1
        done = (min(today, goal.end_date) - goal.start_date).days + 1
        return max(0.0, min(1.0, done / total))

    @classmethod
    def evaluate(cls, user: User, goal: FitnessGoal, today: date | None = None) -> GoalProgress:
        today = today or date.today()
        p = GoalProgress(goal=goal)
        if goal.start_date > today:
            p.message = f"Starts on {goal.start_date.isoformat()}"
            return p
        target = float(goal.target_value)

        if goal.goal_type in ("FREQUENCY", "DURATION"):
            ws, we = week_bounds(today)
            ws = max(ws, goal.start_date)
            workouts = WorkoutRepository.in_range(user.user_id, ws, min(we, today))
            if not workouts:
                p.message = "No data yet - log a workout this week."
                return p
            if goal.goal_type == "FREQUENCY":
                value, unit = len(workouts), "sessions"
            else:
                value, unit = sum(w.duration_minutes for w in workouts), "minutes"
            p.percent = round(value / target * 100, 1)
            p.detail = f"{value:g} of {target:g} {unit} this week"
            p.status = cls._status(p.percent, (today.weekday() + 1) / 7)
            return p

        if goal.goal_type == "CALORIES":
            end = min(today, goal.end_date) if goal.end_date else today
            totals = MealRepository.daily_calorie_totals(user.user_id, goal.start_date, end)
            if not totals:
                p.message = "No data yet - log a meal."
                return p
            within = sum(1 for kcal in totals.values()
                         if abs(kcal - target) <= c.CALORIE_TOLERANCE * target)
            p.percent = round(within / len(totals) * 100, 1)
            p.detail = f"{within} of {len(totals)} logged days within 10 % of {target:g} kcal"
            share = cls._period_share(goal, today)
            p.status = cls._status(p.percent, share if share is not None
                                   else c.OPEN_ENDED_CALORIE_ON_TRACK)
            return p

        first = WeightRepository.first_on_or_after(user.user_id, goal.start_date)
        latest = WeightRepository.latest_on_or_before(user.user_id, today)
        if first is None or latest is None or latest.measurement_date < goal.start_date:
            p.message = "Record a weight entry to see progress."
            return p
        start_w, latest_w = float(first.weight_kg), float(latest.weight_kg)
        span = abs(start_w - target)
        if span == 0:
            pct = 100.0 if latest_w == target else 0.0
        elif (target - start_w) * (latest_w - start_w) < 0:
            pct = 0.0
        else:
            pct = min(100.0, abs(start_w - latest_w) / span * 100)
        p.percent = round(pct, 1)
        p.detail = f"Start {start_w:g} kg - latest {latest_w:g} kg - target {target:g} kg"
        share = cls._period_share(goal, today)
        if share is None:
            p.status = "Achieved" if pct >= 100 else ("On track" if pct > 0 else "Behind")
        else:
            p.status = cls._status(p.percent, share)
        return p

    @classmethod
    def active_progress(cls, user: User, today: date | None = None):
        return [cls.evaluate(user, g, today) for g in GoalRepository.list_active(user.user_id)]
