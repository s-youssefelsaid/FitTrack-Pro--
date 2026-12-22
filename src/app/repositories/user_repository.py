from sqlalchemy import func, select

from ..extensions import db
from ..models import User
from .base import BaseRepository


class UserRepository(BaseRepository):
    model = User
    id_column = "user_id"

    @staticmethod
    def find_by_email(email: str):
        return db.session.scalar(select(User).where(func.lower(User.email) == email.strip().lower()))

    @staticmethod
    def email_taken(email: str, exclude_user_id=None) -> bool:
        stmt = select(User.user_id).where(func.lower(User.email) == email.strip().lower())
        if exclude_user_id is not None:
            stmt = stmt.where(User.user_id != exclude_user_id)
        return db.session.scalar(stmt) is not None
