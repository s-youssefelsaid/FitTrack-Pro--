from sqlalchemy import delete, select

from ..extensions import db
from ..models import SmartRecommendation


class RecommendationRepository:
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

    @staticmethod
    def get_owned(rec_id: int, user_id: int):
        return db.session.scalar(select(SmartRecommendation).where(
            SmartRecommendation.recommendation_id == rec_id, SmartRecommendation.user_id == user_id))

    @staticmethod
    def save() -> None:
        db.session.commit()
