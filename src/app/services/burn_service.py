from bisect import bisect_right

from ..core.settings import settings
from ..models import User
from ..repositories.weight_repository import WeightRepository


class WeightLookup:
    def __init__(self, user_id: int):
        entries = WeightRepository.list_for_user(user_id, newest_first=False)
        self.dates = [e.measurement_date for e in entries]
        self.values = [float(e.weight_kg) for e in entries]

    def on_or_before(self, day):
        i = bisect_right(self.dates, day)
        return self.values[i - 1] if i else None


class BurnService:
    @staticmethod
    def estimate(workout, weight_kg):
        met = settings().met_for(workout.activity_type)
        if met is None or weight_kg is None:
            return None
        return round(met * weight_kg * workout.duration_minutes / 60, 1)

    @classmethod
    def for_workouts(cls, user: User, workouts):
        lookup = WeightLookup(user.user_id)
        rows, total, excluded = [], 0.0, 0
        for w in workouts:
            kcal = cls.estimate(w, lookup.on_or_before(w.workout_date))
            if kcal is None:
                excluded += 1
            else:
                total += kcal
            rows.append((w, kcal))
        return {"rows": rows, "kcal": round(total, 1), "counted": len(workouts) - excluded,
                "excluded": excluded}
