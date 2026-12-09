from sqlalchemy import func, or_, select

from ..extensions import db
from ..models import Food


class FoodRepository:
    @staticmethod
    def visible_to(user_id: int):
        return db.session.scalars(
            select(Food).where(or_(Food.source == "SYSTEM", Food.owner_user_id == user_id))
            .order_by(Food.source.desc(), Food.food_name)).all()

    @staticmethod
    def custom_for(user_id: int):
        return db.session.scalars(select(Food).where(
            Food.source == "CUSTOM", Food.owner_user_id == user_id).order_by(Food.food_name)).all()

    @staticmethod
    def get_visible(food_id: int, user_id: int):
        return db.session.scalar(select(Food).where(
            Food.food_id == food_id,
            or_(Food.source == "SYSTEM", Food.owner_user_id == user_id)))

    @staticmethod
    def get_owned_custom(food_id: int, user_id: int):
        return db.session.scalar(select(Food).where(
            Food.food_id == food_id, Food.source == "CUSTOM", Food.owner_user_id == user_id))

    @staticmethod
    def custom_name_exists(user_id: int, name: str, exclude_id=None) -> bool:
        stmt = select(Food.food_id).where(Food.owner_user_id == user_id,
                                          func.lower(Food.food_name) == name.strip().lower())
        if exclude_id is not None:
            stmt = stmt.where(Food.food_id != exclude_id)
        return db.session.scalar(stmt) is not None

    @staticmethod
    def add(food: Food) -> Food:
        db.session.add(food)
        db.session.commit()
        return food

    @staticmethod
    def save() -> None:
        db.session.commit()
