from .. import config as c
from ..models import User
from ..repositories.meal_repository import MealRepository
from ..repositories.weight_repository import WeightRepository
from ..repositories.workout_repository import WorkoutRepository
from .analytics_service import AnalyticsService
from .burn_service import BurnService
from .period_service import Period
from .progress_service import ProgressService


class ReportService:
    @staticmethod
    def build(user: User, period: Period) -> dict:
        workouts = WorkoutRepository.in_range(user.user_id, period.start, period.end)
        kcal = MealRepository.daily_calorie_totals(user.user_id, period.start, period.end)
        weights = [e for e in WeightRepository.list_for_user(user.user_id, newest_first=False)
                   if period.start <= e.measurement_date <= period.end]
        if not (workouts or kcal or weights):
            return {"period": period, "empty": True}

        burn = BurnService.for_workouts(user, workouts)
        by_activity = {}
        for w, est in burn["rows"]:
            row = by_activity.setdefault(w.activity_type, {"activity": w.activity_type, "sessions": 0,
                                                           "minutes": 0, "kcal": 0.0, "excluded": 0})
            row["sessions"] += 1
            row["minutes"] += w.duration_minutes
            if est is None:
                row["excluded"] += 1
            else:
                row["kcal"] = round(row["kcal"] + est, 1)
        activities = [by_activity[a] for a in c.ACTIVITY_TYPES if a in by_activity]

        target = AnalyticsService.calorie_target(user)
        avg = round(sum(kcal.values()) / len(kcal), 1) if kcal else None
        weight = None
        if weights:
            first, last = float(weights[0].weight_kg), float(weights[-1].weight_kg)
            weight = {"start": first, "end": last, "change": round(last - first, 1),
                      "start_date": weights[0].measurement_date,
                      "end_date": weights[-1].measurement_date, "count": len(weights)}
        return {
            "period": period,
            "empty": False,
            "activities": activities,
            "sessions": len(workouts),
            "minutes": sum(w.duration_minutes for w in workouts),
            "burn": burn,
            "avg_kcal": avg,
            "logged_days": len(kcal),
            "target": target,
            "target_diff": round(avg - target, 1) if avg is not None and target else None,
            "weight": weight,
            "progress": ProgressService.active_progress(user, period.end),
        }
