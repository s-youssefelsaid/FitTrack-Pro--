from datetime import UTC, datetime, timedelta

from .. import config as c
from ..core.settings import settings
from ..models import Reminder, User
from ..repositories.reminder_repository import ReminderRepository
from .errors import ConflictError, NotFoundError, ValidationError
from .validator import InputValidator


class ReminderService:
    @staticmethod
    def _validate(form):
        v = InputValidator()
        rtype = v.choice("reminder_type", form.get("reminder_type"), list(c.REMINDER_TYPES),
                         label="Type")
        raw_time = (form.get("reminder_time") or "").strip()
        at = None
        if not raw_time:
            v.fail("reminder_time", "Time is required.")
        else:
            try:
                at = datetime.strptime(raw_time, "%H:%M").time()
            except ValueError:
                v.fail("reminder_time", "Enter a valid time (HH:MM).")
        get = form.getlist if hasattr(form, "getlist") else (lambda k: form.get(k, []))
        days = sorted({int(d) for d in get("days") if str(d).isdigit() and 0 <= int(d) <= 6})
        if not days:
            v.fail("days", "Choose at least one day.")
        label = v.text("label", form.get("label"), required=False, max_len=c.REMINDER_LABEL_MAX,
                       label="Label")
        if not v.ok:
            raise ValidationError(v.errors)
        return rtype, at, ",".join(str(d) for d in days), label

    @classmethod
    def create(cls, user: User, form) -> Reminder:
        rtype, at, days, label = cls._validate(form)
        if ReminderRepository.count_for_user(user.user_id) >= c.REMINDER_MAX:
            raise ConflictError(f"You can have at most {c.REMINDER_MAX} reminders.")
        return ReminderRepository.add(Reminder(user_id=user.user_id, reminder_type=rtype,
                                               reminder_time=at, days_of_week=days, label=label))

    @staticmethod
    def get_owned(user: User, reminder_id: int) -> Reminder:
        r = ReminderRepository.get_owned(reminder_id, user.user_id)
        if r is None:
            raise NotFoundError("Reminder not found.")
        return r

    @classmethod
    def update(cls, user: User, reminder_id: int, form) -> Reminder:
        r = cls.get_owned(user, reminder_id)
        r.reminder_type, r.reminder_time, r.days_of_week, r.label = cls._validate(form)
        ReminderRepository.save()
        return r

    @classmethod
    def set_active(cls, user: User, reminder_id: int, active: bool) -> Reminder:
        r = cls.get_owned(user, reminder_id)
        r.is_active = active
        ReminderRepository.save()
        return r

    @classmethod
    def delete(cls, user: User, reminder_id: int) -> None:
        ReminderRepository.delete(cls.get_owned(user, reminder_id))

    @staticmethod
    def list(user: User):
        return ReminderRepository.list_for_user(user.user_id)

    @staticmethod
    def local_now(offset_minutes) -> datetime:
        try:
            offset = int(offset_minutes)
        except (TypeError, ValueError):
            return datetime.now()
        if not -840 <= offset <= 840:
            return datetime.now()
        return datetime.now(UTC).replace(tzinfo=None) - timedelta(minutes=offset)

    @staticmethod
    def due(user: User, now: datetime) -> list:
        window = timedelta(minutes=settings().reminder_window_minutes)
        start = now - window
        due = []
        for r in ReminderRepository.active_for_user(user.user_id):
            if now.weekday() not in r.days:
                continue
            at = datetime.combine(now.date(), r.reminder_time)
            if start < at <= now:
                due.append(r)
        return sorted(due, key=lambda r: r.reminder_time)
