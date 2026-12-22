from sqlalchemy import func, select

from ..extensions import db
from ..models import Reminder


class ReminderRepository:
    @staticmethod
    def list_for_user(user_id: int):
        return db.session.scalars(select(Reminder).where(Reminder.user_id == user_id)
                                  .order_by(Reminder.reminder_time)).all()

    @staticmethod
    def active_for_user(user_id: int):
        return db.session.scalars(select(Reminder).where(Reminder.user_id == user_id,
                                                         Reminder.is_active.is_(True))).all()

    @staticmethod
    def count_for_user(user_id: int) -> int:
        return db.session.scalar(select(func.count()).where(Reminder.user_id == user_id)) or 0

    @staticmethod
    def get_owned(reminder_id: int, user_id: int):
        return db.session.scalar(select(Reminder).where(Reminder.reminder_id == reminder_id,
                                                        Reminder.user_id == user_id))

    @staticmethod
    def add(reminder: Reminder) -> Reminder:
        db.session.add(reminder)
        db.session.commit()
        return reminder

    @staticmethod
    def delete(reminder: Reminder) -> None:
        db.session.delete(reminder)
        db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()
