from datetime import date

from ..models import User
from ..repositories.goal_repository import GoalRepository
from ..repositories.meal_repository import MealRepository
from ..repositories.weight_repository import WeightRepository
from ..repositories.workout_repository import WorkoutRepository
from .burn_service import BurnService
from .nutrition_service import NutritionService
from .period_service import Period
from .progress_service import ProgressService


class AnalyticsService:
    @staticmethod
    def calorie_target(user: User):
        goal = GoalRepository.find_active_of_type(user.user_id, "CALORIES")
        return float(goal.target_value) if goal else None

    @classmethod
    def day_summary(cls, user: User, day: date) -> dict:
        workouts = WorkoutRepository.in_range(user.user_id, day, day)
        burn = BurnService.for_workouts(user, workouts)
        return {
            "day": day,
            "workouts": workouts,
            "sessions": len(workouts),
            "minutes": sum(w.duration_minutes for w in workouts),
            "burn": burn,
            "nutrition": NutritionService.day_summary(user, day),
            "latest_weight": WeightRepository.latest_on_or_before(user.user_id, day),
            "progress": ProgressService.active_progress(user, day),
            "is_new": not (WorkoutRepository.count_for_user(user.user_id)
                           or MealRepository.count_for_user(user.user_id)
                           or WeightRepository.list_for_user(user.user_id)
                           or GoalRepository.list_for_user(user.user_id)),
        }

    @classmethod
    def charts(cls, user: User, period: Period) -> dict:
        workouts = WorkoutRepository.in_range(user.user_id, period.start, period.end)
        minutes = {d: 0 for d in period.days}
        for w in workouts:
            minutes[w.workout_date] += w.duration_minutes
        kcal = MealRepository.daily_calorie_totals(user.user_id, period.start, period.end)
        weights = [e for e in WeightRepository.list_for_user(user.user_id, newest_first=False)
                   if period.start <= e.measurement_date <= period.end]
        labels = [d.isoformat() for d in period.days]
        return {
            "labels": labels,
            "minutes": [minutes[d] for d in period.days],
            "calories": [round(kcal[d], 1) if d in kcal else None for d in period.days],
            "target": cls.calorie_target(user),
            "weight": [{"x": e.measurement_date.isoformat(), "y": float(e.weight_kg)} for e in weights],
            "has_workouts": bool(workouts),
            "has_meals": bool(kcal),
            "has_weights": bool(weights),
            "sessions": len(workouts),
            "total_minutes": sum(w.duration_minutes for w in workouts),
            "avg_kcal": round(sum(kcal.values()) / len(kcal), 1) if kcal else None,
            "logged_days": len(kcal),
        }
