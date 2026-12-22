from sqlalchemy import delete, select

from ..extensions import db
from ..models import SmartRecommendation
from .base import BaseRepository


class RecommendationRepository(BaseRepository):
    model = SmartRecommendation
    id_column = "recommendation_id"

    @staticmethod
    def dismissed_since(user_id: int, since) -> list:
        return db.session.scalars(select(SmartRecommendation).where(
            SmartRecommendation.user_id == user_id, SmartRecommendation.status == "DISMISSED",
            SmartRecommendation.dismissed_at >= since)).all()

    @staticmethod
    def replace_active(user_id: int, recs: list) -> list:
        db.session.execute(delete(SmartRecommendation).where(
            SmartRecommendation.user_id == user_id, SmartRecommendation.status == "ACTIVE"))
        db.session.add_all(recs)
        db.session.commit()
        return recs
