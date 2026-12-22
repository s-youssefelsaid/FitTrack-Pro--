from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..extensions import db


class DuplicateRecordError(Exception):
    pass


class BaseRepository:
    model = None
    id_column = None
    owner_column = "user_id"

    @classmethod
    def _id(cls):
        return getattr(cls.model, cls.id_column)

    @classmethod
    def _owner(cls):
        return getattr(cls.model, cls.owner_column)

    @classmethod
    def get(cls, record_id: int):
        return db.session.get(cls.model, record_id)

    @classmethod
    def get_owned(cls, record_id: int, user_id: int):
        return db.session.scalar(select(cls.model).where(cls._id() == record_id, cls._owner() == user_id))

    @classmethod
    def count_for_user(cls, user_id: int) -> int:
        return db.session.scalar(select(func.count()).select_from(cls.model)
                                 .where(cls._owner() == user_id)) or 0

    @staticmethod
    def add(record):
        db.session.add(record)
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise DuplicateRecordError(str(exc.orig)) from exc
        return record

    @staticmethod
    def delete(record, commit=True) -> None:
        db.session.delete(record)
        if commit:
            db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        db.session.rollback()
