from sqlalchemy import func, or_, select, update

from ..extensions import db
from ..models import FavoriteRoutine, RoutineShare, Workout, WorkoutRoutine


def _active_share_ids(user_id: int):
    return select(RoutineShare.routine_id).where(RoutineShare.recipient_user_id == user_id,
                                                 RoutineShare.revoked_at.is_(None))


class RoutineRepository:
    @staticmethod
    def get_owned(routine_id: int, user_id: int):
        return db.session.scalar(select(WorkoutRoutine).where(
            WorkoutRoutine.routine_id == routine_id, WorkoutRoutine.owner_user_id == user_id))

    @staticmethod
    def get_visible(routine_id: int, user_id: int):
        return db.session.scalar(select(WorkoutRoutine).where(
            WorkoutRoutine.routine_id == routine_id,
            or_(WorkoutRoutine.owner_user_id == user_id,
                WorkoutRoutine.routine_id.in_(_active_share_ids(user_id)))))

    @staticmethod
    def list_owned(user_id: int, title=None, category=None, sort="title"):
        stmt = select(WorkoutRoutine).where(WorkoutRoutine.owner_user_id == user_id)
        if title:
            stmt = stmt.where(func.lower(WorkoutRoutine.title).like(f"%{title.lower()}%"))
        if category:
            stmt = stmt.where(WorkoutRoutine.category == category)
        order = {"category": (WorkoutRoutine.category, WorkoutRoutine.title),
                 "newest": (WorkoutRoutine.created_at.desc(),)}.get(sort, (func.lower(WorkoutRoutine.title),))
        return db.session.scalars(stmt.order_by(*order)).all()

    @staticmethod
    def list_shared_with(user_id: int):
        return db.session.scalars(select(WorkoutRoutine).where(
            WorkoutRoutine.routine_id.in_(_active_share_ids(user_id)))
            .order_by(func.lower(WorkoutRoutine.title))).all()

    @staticmethod
    def list_visible(user_id: int):
        return db.session.scalars(select(WorkoutRoutine).where(
            or_(WorkoutRoutine.owner_user_id == user_id,
                WorkoutRoutine.routine_id.in_(_active_share_ids(user_id))))).all()

    @staticmethod
    def title_exists(user_id: int, title: str, exclude_id=None) -> bool:
        stmt = select(WorkoutRoutine.routine_id).where(
            WorkoutRoutine.owner_user_id == user_id,
            func.lower(WorkoutRoutine.title) == title.strip().lower())
        if exclude_id is not None:
            stmt = stmt.where(WorkoutRoutine.routine_id != exclude_id)
        return db.session.scalar(stmt) is not None

    @staticmethod
    def last_used(user_id: int) -> dict:
        rows = db.session.execute(select(Workout.routine_id, func.max(Workout.workout_date))
                                  .where(Workout.user_id == user_id, Workout.routine_id.isnot(None))
                                  .group_by(Workout.routine_id)).all()
        return dict(rows)

    @staticmethod
    def add(routine: WorkoutRoutine) -> WorkoutRoutine:
        db.session.add(routine)
        db.session.commit()
        return routine

    @staticmethod
    def delete(routine: WorkoutRoutine) -> None:
        db.session.execute(update(Workout).where(Workout.routine_id == routine.routine_id)
                           .values(routine_id=None))
        db.session.delete(routine)
        db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        db.session.rollback()


class ShareRepository:
    @staticmethod
    def active_for(routine_id: int, recipient_id: int):
        return db.session.scalar(select(RoutineShare).where(
            RoutineShare.routine_id == routine_id, RoutineShare.recipient_user_id == recipient_id,
            RoutineShare.revoked_at.is_(None)))

    @staticmethod
    def get_for_routine(share_id: int, routine_id: int):
        return db.session.scalar(select(RoutineShare).where(
            RoutineShare.share_id == share_id, RoutineShare.routine_id == routine_id))

    @staticmethod
    def list_for_routine(routine_id: int):
        return db.session.scalars(select(RoutineShare).where(RoutineShare.routine_id == routine_id)
                                  .order_by(RoutineShare.shared_at.desc())).all()

    @staticmethod
    def add(share: RoutineShare) -> RoutineShare:
        db.session.add(share)
        db.session.commit()
        return share

    @staticmethod
    def save() -> None:
        db.session.commit()


class FavoriteRepository:
    @staticmethod
    def get(user_id: int, routine_id: int):
        return db.session.scalar(select(FavoriteRoutine).where(
            FavoriteRoutine.user_id == user_id, FavoriteRoutine.routine_id == routine_id))

    @staticmethod
    def list_for_user(user_id: int):
        return db.session.scalars(select(FavoriteRoutine).where(FavoriteRoutine.user_id == user_id)
                                  .order_by(FavoriteRoutine.saved_at.desc())).all()

    @staticmethod
    def routine_ids(user_id: int) -> set:
        return set(db.session.scalars(select(FavoriteRoutine.routine_id)
                                      .where(FavoriteRoutine.user_id == user_id)).all())

    @staticmethod
    def add(fav: FavoriteRoutine) -> FavoriteRoutine:
        db.session.add(fav)
        db.session.commit()
        return fav

    @staticmethod
    def delete(fav: FavoriteRoutine, commit=True) -> None:
        db.session.delete(fav)
        if commit:
            db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()
