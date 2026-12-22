import csv
import io
from datetime import date

from .. import config as c
from ..models import User
from ..repositories.meal_repository import MealRepository
from ..repositories.water_repository import WaterRepository
from ..repositories.weight_repository import WeightRepository
from ..repositories.workout_repository import WorkoutRepository
from .errors import NotFoundError


def _num(v):
    return "" if v is None else f"{float(v):g}"


class ExportService:
    @staticmethod
    def rows(user: User, kind: str):
        if kind == "workouts":
            header = ["date", "activity", "duration_minutes", "notes", "exercise_no", "exercise", "sets",
                      "repetitions", "resistance_kg"]
            rows = []
            for w in WorkoutRepository.all_for_user(user.user_id):
                base = [w.workout_date.isoformat(), w.activity_type, w.duration_minutes, w.notes or ""]
                if not w.exercises:
                    rows.append(base + ["", "", "", "", ""])
                for e in w.exercises:
                    rows.append(base + [e.sequence_number, e.exercise_name, e.sets, e.repetitions,
                                        _num(e.resistance)])
            return header, rows
        if kind == "meals":
            header = ["date", "meal_type", "food", "servings", "kcal", "protein_g", "carbs_g", "fat_g",
                      "notes"]
            return header, [[m.meal_date.isoformat(), m.meal_type, m.food_name_snapshot,
                             _num(m.serving_quantity), _num(m.estimated_calories), _num(m.estimated_protein),
                             _num(m.estimated_carbs), _num(m.estimated_fat), m.notes or ""]
                            for m in MealRepository.all_for_user(user.user_id)]
        if kind == "weights":
            entries = WeightRepository.list_for_user(user.user_id, False)
            return ["date", "weight_kg", "note"], [[e.measurement_date.isoformat(), _num(e.weight_kg),
                                                    e.note or ""] for e in entries]
        if kind == "water":
            return ["date", "amount_ml"], [[e.entry_date.isoformat(), e.amount_ml]
                                           for e in WaterRepository.all_for_user(user.user_id)]
        raise NotFoundError("Unknown export type.")

    @classmethod
    def csv(cls, user: User, kind: str):
        if kind not in c.EXPORT_TYPES:
            raise NotFoundError("Unknown export type.")
        header, rows = cls.rows(user, kind)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(header)
        writer.writerows(rows)
        return f"fittrack_{kind}_{date.today().isoformat()}.csv", buf.getvalue(), len(rows)
