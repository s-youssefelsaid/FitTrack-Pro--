from sqlalchemy import select

from ..extensions import db
from ..models import Reminder
from .base import BaseRepository


class ReminderRepository(BaseRepository):
    model = Reminder
    id_column = "reminder_id"

    @staticmethod
    def list_for_user(user_id: int):
        return db.session.scalars(select(Reminder).where(Reminder.user_id == user_id)
                                  .order_by(Reminder.reminder_time)).all()

    @staticmethod
    def active_for_user(user_id: int):
        return db.session.scalars(select(Reminder).where(Reminder.user_id == user_id,
                                                         Reminder.is_active.is_(True))).all()
