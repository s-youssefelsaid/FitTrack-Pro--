from datetime import date, timedelta

from ..models import User
from ..repositories.workout_repository import WorkoutRepository


class InsightService:
    @staticmethod
    def personal_records(user: User) -> list:
        best = {}
        for entry, day in WorkoutRepository.exercises_with_dates(user.user_id):
            key = entry.exercise_name.strip().lower()
            rec = best.setdefault(key, {"exercise": entry.exercise_name.strip(), "sessions": 0,
                                        "max_resistance": None, "max_resistance_date": None,
                                        "max_volume": None, "max_volume_date": None,
                                        "max_reps": 0, "max_reps_date": None})
            rec["sessions"] += 1
            if entry.repetitions > rec["max_reps"]:
                rec["max_reps"], rec["max_reps_date"] = entry.repetitions, day
            if entry.resistance is not None:
                res, vol = float(entry.resistance), entry.volume
                if rec["max_resistance"] is None or res > rec["max_resistance"]:
                    rec["max_resistance"], rec["max_resistance_date"] = res, day
                if rec["max_volume"] is None or vol > rec["max_volume"]:
                    rec["max_volume"], rec["max_volume_date"] = vol, day
        return sorted(best.values(), key=lambda r: r["exercise"].lower())

    @staticmethod
    def longest_by_activity(user: User) -> list:
        longest = {}
        for w in WorkoutRepository.all_for_user(user.user_id):
            cur = longest.get(w.activity_type)
            if cur is None or w.duration_minutes > cur["minutes"]:
                longest[w.activity_type] = {"activity": w.activity_type, "minutes": w.duration_minutes,
                                            "date": w.workout_date}
        return sorted(longest.values(), key=lambda r: -r["minutes"])

    @staticmethod
    def streaks(user: User, today: date | None = None) -> dict:
        today = today or date.today()
        days = [d for d in WorkoutRepository.workout_dates(user.user_id) if d <= today]
        if not days:
            return {"current": 0, "longest": 0, "last": None}
        longest, run = 1, 1
        for prev, cur in zip(days, days[1:]):
            run = run + 1 if cur - prev == timedelta(days=1) else 1
            longest = max(longest, run)
        current = 0
        if today - days[-1] <= timedelta(days=1):
            current = 1
            for prev, cur in zip(reversed(days[:-1]), reversed(days[1:])):
                if cur - prev != timedelta(days=1):
                    break
                current += 1
        return {"current": current, "longest": longest, "last": days[-1]}
