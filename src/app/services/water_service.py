from datetime import date

from .. import config as c
from ..models import User, WaterEntry
from ..repositories.user_repository import UserRepository
from ..repositories.water_repository import WaterRepository
from .errors import NotFoundError, ValidationError
from .validator import InputValidator


class WaterService:
    @staticmethod
    def add(user: User, form) -> WaterEntry:
        v = InputValidator()
        day = v.date_value("entry_date", form.get("entry_date"), label="Date")
        amount = v.number("amount_ml", form.get("amount_ml"), lo=c.WATER_AMOUNT_MIN, hi=c.WATER_AMOUNT_MAX,
                          integer=True, label="Amount (ml)")
        if not v.ok:
            raise ValidationError(v.errors)
        return WaterRepository.add(WaterEntry(user_id=user.user_id, entry_date=day, amount_ml=amount))

    @staticmethod
    def delete(user: User, water_id: int) -> None:
        entry = WaterRepository.get_owned(water_id, user.user_id)
        if entry is None:
            raise NotFoundError("Water entry not found.")
        WaterRepository.delete(entry)

    @staticmethod
    def set_target(user: User, form) -> None:
        v = InputValidator()
        target = v.number("water_target_ml", form.get("water_target_ml"), lo=c.WATER_TARGET_MIN,
                          hi=c.WATER_TARGET_MAX, integer=True, required=False, label="Daily target (ml)")
        if not v.ok:
            raise ValidationError(v.errors)
        user.water_target_ml = target
        UserRepository.save()

    @staticmethod
    def day(user: User, day: date | None = None) -> dict:
        day = day or date.today()
        entries = WaterRepository.for_day(user.user_id, day)
        total = sum(e.amount_ml for e in entries)
        target = user.water_target_ml
        return {"day": day, "entries": entries, "total": total, "target": target,
                "pct": round(total / target * 100, 1) if target else None,
                "remaining": max(0, target - total) if target else None}
