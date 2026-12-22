from sqlalchemy import func, select

from ..extensions import db
from ..models import WaterEntry
from .base import BaseRepository


class WaterRepository(BaseRepository):
    model = WaterEntry
    id_column = "water_id"

    @staticmethod
    def for_day(user_id: int, day):
        return db.session.scalars(select(WaterEntry).where(WaterEntry.user_id == user_id,
                                                           WaterEntry.entry_date == day)
                                  .order_by(WaterEntry.created_at)).all()

    @staticmethod
    def daily_totals(user_id: int, start, end) -> dict:
        rows = db.session.execute(select(WaterEntry.entry_date, func.sum(WaterEntry.amount_ml))
                                  .where(WaterEntry.user_id == user_id, WaterEntry.entry_date >= start,
                                         WaterEntry.entry_date <= end)
                                  .group_by(WaterEntry.entry_date)).all()
        return {d: int(t) for d, t in rows}

    @staticmethod
    def all_for_user(user_id: int):
        return db.session.scalars(select(WaterEntry).where(WaterEntry.user_id == user_id)
                                  .order_by(WaterEntry.entry_date, WaterEntry.created_at)).all()
