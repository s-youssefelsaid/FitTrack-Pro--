from .. import config as c
from ..models import User, WeightEntry
from ..repositories.weight_repository import WeightRepository
from .errors import ConflictError, NotFoundError, ValidationError
from .validator import InputValidator


class WeightService:
    @staticmethod
    def _validate(form):
        v = InputValidator()
        day = v.date_value("measurement_date", form.get("measurement_date"), label="Date")
        kg = v.number("weight_kg", form.get("weight_kg"), lo=c.WEIGHT_MIN, hi=c.WEIGHT_MAX,
                      decimals=1, label="Weight (kg)")
        note = v.text("note", form.get("note"), required=False, max_len=200, label="Note")
        if not v.ok:
            raise ValidationError(v.errors)
        return day, kg, note

    @classmethod
    def record(cls, user: User, form: dict) -> WeightEntry:
        day, kg, note = cls._validate(form)
        existing = WeightRepository.find_by_date(user.user_id, day)
        if existing:
            if form.get("replace") != "1":
                raise ConflictError(f"You already recorded {existing.weight_kg} kg on "
                                    f"{day.isoformat()}. Replace it?")
            existing.weight_kg, existing.note = kg, note
            WeightRepository.save()
            return existing
        return WeightRepository.add(WeightEntry(user_id=user.user_id, measurement_date=day,
                                                weight_kg=kg, note=note))

    @staticmethod
    def get_owned(user: User, weight_id: int) -> WeightEntry:
        entry = WeightRepository.get_owned(weight_id, user.user_id)
        if entry is None:
            raise NotFoundError("Weight entry not found.")
        return entry

    @classmethod
    def update(cls, user: User, weight_id: int, form: dict) -> WeightEntry:
        entry = cls.get_owned(user, weight_id)
        day, kg, note = cls._validate(form)
        if WeightRepository.find_by_date(user.user_id, day, exclude_id=entry.weight_id):
            raise ValidationError({"measurement_date": "Another entry already exists on this date."})
        entry.measurement_date, entry.weight_kg, entry.note = day, kg, note
        WeightRepository.save()
        return entry

    @classmethod
    def delete(cls, user: User, weight_id: int) -> None:
        WeightRepository.delete(cls.get_owned(user, weight_id))

    @staticmethod
    def history(user: User):
        entries = WeightRepository.list_for_user(user.user_id)
        chart = [{"x": e.measurement_date.isoformat(), "y": float(e.weight_kg)}
                 for e in reversed(entries)]
        return entries, chart

    @staticmethod
    def latest(user: User):
        entries = WeightRepository.list_for_user(user.user_id)
        return entries[0] if entries else None
