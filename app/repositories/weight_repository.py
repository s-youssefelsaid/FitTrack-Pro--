from sqlalchemy import select

from ..extensions import db
from ..models import WeightEntry


class WeightRepository:
    @staticmethod
    def list_for_user(user_id: int, newest_first=True):
        order = WeightEntry.measurement_date.desc() if newest_first else WeightEntry.measurement_date
        return db.session.scalars(
            select(WeightEntry).where(WeightEntry.user_id == user_id).order_by(order)).all()

    @staticmethod
    def get_owned(weight_id: int, user_id: int):
        return db.session.scalar(select(WeightEntry).where(
            WeightEntry.weight_id == weight_id, WeightEntry.user_id == user_id))

    @staticmethod
    def find_by_date(user_id: int, day, exclude_id=None):
        stmt = select(WeightEntry).where(WeightEntry.user_id == user_id,
                                         WeightEntry.measurement_date == day)
        if exclude_id is not None:
            stmt = stmt.where(WeightEntry.weight_id != exclude_id)
        return db.session.scalar(stmt)

    @staticmethod
    def latest_on_or_before(user_id: int, day):
        return db.session.scalar(
            select(WeightEntry).where(WeightEntry.user_id == user_id,
                                      WeightEntry.measurement_date <= day)
            .order_by(WeightEntry.measurement_date.desc()).limit(1))

    @staticmethod
    def first_on_or_after(user_id: int, day):
        return db.session.scalar(
            select(WeightEntry).where(WeightEntry.user_id == user_id,
                                      WeightEntry.measurement_date >= day)
            .order_by(WeightEntry.measurement_date).limit(1))

    @staticmethod
    def add(entry: WeightEntry) -> WeightEntry:
        db.session.add(entry)
        db.session.commit()
        return entry

    @staticmethod
    def delete(entry: WeightEntry) -> None:
        db.session.delete(entry)
        db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()
