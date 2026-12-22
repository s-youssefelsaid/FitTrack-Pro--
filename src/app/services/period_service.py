from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from .. import config as c
from .errors import ValidationError
from .validator import InputValidator


@dataclass
class Period:
    start: date
    end: date
    preset: str

    @property
    def days(self):
        return [self.start + timedelta(days=i) for i in range((self.end - self.start).days + 1)]

    @property
    def label(self):
        return f"{self.start.isoformat()} → {self.end.isoformat()}"


class PeriodService:
    @staticmethod
    def preset(name: str, today: date) -> Period:
        if name == "last_7":
            return Period(today - timedelta(days=6), today, name)
        if name == "this_month":
            last = monthrange(today.year, today.month)[1]
            return Period(today.replace(day=1), today.replace(day=last), name)
        if name == "last_30":
            return Period(today - timedelta(days=29), today, name)
        monday = today - timedelta(days=today.weekday())
        return Period(monday, monday + timedelta(days=6), "this_week")

    @classmethod
    def resolve(cls, args, today: date | None = None, default: str = "this_week") -> Period:
        today = today or date.today()
        name = args.get("period") or default
        if name not in c.PERIOD_PRESETS:
            name = default
        if name != "custom":
            return cls.preset(name, today)
        v = InputValidator()
        start = v.date_value("start", args.get("start"), allow_future=True, label="From")
        end = v.date_value("end", args.get("end"), allow_future=True, label="To")
        if start and end:
            if start > end:
                v.fail("end", "Start date must not be after end date.")
            elif (end - start).days + 1 > c.RANGE_MAX_DAYS:
                v.fail("end", f"The range can be at most {c.RANGE_MAX_DAYS} days.")
        if not v.ok:
            raise ValidationError(v.errors)
        return Period(start, end, "custom")
