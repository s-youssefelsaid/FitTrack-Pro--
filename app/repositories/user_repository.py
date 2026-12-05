from sqlalchemy import func, select

from ..extensions import db
from ..models import User


class UserRepository:
    @staticmethod
    def get(user_id: int):
        return db.session.get(User, user_id)

    @staticmethod
    def find_by_email(email: str):
        return db.session.scalar(select(User).where(func.lower(User.email) == email.strip().lower()))

    @staticmethod
    def email_taken(email: str, exclude_user_id=None) -> bool:
        stmt = select(User.user_id).where(func.lower(User.email) == email.strip().lower())
        if exclude_user_id is not None:
            stmt = stmt.where(User.user_id != exclude_user_id)
        return db.session.scalar(stmt) is not None

    @staticmethod
    def add(user: User) -> User:
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def save() -> None:
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        db.session.rollback()
