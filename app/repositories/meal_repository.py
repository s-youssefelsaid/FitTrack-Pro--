from sqlalchemy import func, or_, select

from ..extensions import db
from ..models import MealEntry


class MealRepository:
    @staticmethod
    def get_owned(entry_id: int, user_id: int):
        return db.session.scalar(select(MealEntry).where(
            MealEntry.meal_entry_id == entry_id, MealEntry.user_id == user_id))

    @staticmethod
    def for_day(user_id: int, day):
        return db.session.scalars(select(MealEntry).where(
            MealEntry.user_id == user_id, MealEntry.meal_date == day)
            .order_by(MealEntry.meal_type, MealEntry.meal_entry_id)).all()

    @staticmethod
    def in_range(user_id: int, start, end):
        return db.session.scalars(select(MealEntry).where(
            MealEntry.user_id == user_id, MealEntry.meal_date >= start,
            MealEntry.meal_date <= end)).all()

    @staticmethod
    def daily_calorie_totals(user_id: int, start, end):
        rows = db.session.execute(
            select(MealEntry.meal_date, func.sum(MealEntry.estimated_calories))
            .where(MealEntry.user_id == user_id, MealEntry.meal_date >= start,
                   MealEntry.meal_date <= end)
            .group_by(MealEntry.meal_date)).all()
        return {d: float(total) for d, total in rows}

    @staticmethod
    def count_for_user(user_id: int) -> int:
        return db.session.scalar(select(func.count()).where(MealEntry.user_id == user_id)) or 0

    @staticmethod
    def add(entry: MealEntry) -> MealEntry:
        db.session.add(entry)
        db.session.commit()
        return entry

    @staticmethod
    def delete(entry: MealEntry) -> None:
        db.session.delete(entry)
        db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()

    @staticmethod
    def _filtered(user_id, start=None, end=None, meal_type=None, keyword=None):
        stmt = select(MealEntry).where(MealEntry.user_id == user_id)
        if start:
            stmt = stmt.where(MealEntry.meal_date >= start)
        if end:
            stmt = stmt.where(MealEntry.meal_date <= end)
        if meal_type:
            stmt = stmt.where(MealEntry.meal_type == meal_type)
        if keyword:
            like = f"%{keyword.lower()}%"
            stmt = stmt.where(or_(func.lower(MealEntry.food_name_snapshot).like(like),
                                  func.lower(MealEntry.notes).like(like)))
        return stmt

    @classmethod
    def search(cls, user_id, page, page_size, **filters):
        base = cls._filtered(user_id, **filters)
        sub = base.subquery()
        total = db.session.scalar(select(func.count()).select_from(sub)) or 0
        kcal = db.session.scalar(select(func.coalesce(func.sum(sub.c.estimated_calories), 0)))
        items = db.session.scalars(
            base.order_by(MealEntry.meal_date.desc(), MealEntry.meal_entry_id.desc())
            .offset((page - 1) * page_size).limit(page_size)).all()
        return items, total, float(kcal or 0)
