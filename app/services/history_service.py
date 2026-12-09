import math

from .. import config as c
from ..models import User
from ..repositories.meal_repository import MealRepository
from ..repositories.workout_repository import WorkoutRepository
from .errors import ValidationError
from .validator import InputValidator


class HistoryService:
    @staticmethod
    def parse_filters(args, tab):
        v = InputValidator()
        start = v.date_value("start", args.get("start"), required=False, allow_future=True,
                             label="From")
        end = v.date_value("end", args.get("end"), required=False, allow_future=True, label="To")
        v.date_range(start, end, field="end")
        if tab == "meals":
            kind = v.choice("meal_type", args.get("meal_type"), c.MEAL_TYPES, required=False,
                            label="Meal type")
        else:
            kind = v.choice("activity", args.get("activity"), c.ACTIVITY_TYPES, required=False,
                            label="Activity")
        keyword = (args.get("q") or "").strip()[:60] or None
        if not v.ok:
            raise ValidationError(v.errors)
        return start, end, kind, keyword

    @classmethod
    def search(cls, user: User, args, tab="workouts"):
        try:
            page = max(1, int(args.get("page", 1)))
        except (TypeError, ValueError):
            page = 1
        start, end, kind, keyword = cls.parse_filters(args, tab)
        if tab == "meals":
            items, total, sum_value = MealRepository.search(
                user.user_id, page, c.PAGE_SIZE, start=start, end=end, meal_type=kind,
                keyword=keyword)
        else:
            items, total, sum_value = WorkoutRepository.search(
                user.user_id, page, c.PAGE_SIZE, start=start, end=end, activity=kind,
                keyword=keyword)
        return {
            "rows": items, "total": total, "sum": sum_value, "page": page,
            "pages": max(1, math.ceil(total / c.PAGE_SIZE)),
            "filtered": any([start, end, kind, keyword]),
        }
