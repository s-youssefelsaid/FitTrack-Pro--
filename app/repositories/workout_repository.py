from sqlalchemy import func, or_, select

from ..extensions import db
from ..models import ExerciseEntry, Workout


class WorkoutRepository:
    @staticmethod
    def get_owned(workout_id: int, user_id: int):
        return db.session.scalar(select(Workout).where(
            Workout.workout_id == workout_id, Workout.user_id == user_id))

    @staticmethod
    def add(workout: Workout) -> Workout:
        db.session.add(workout)
        db.session.commit()
        return workout

    @staticmethod
    def delete(workout: Workout) -> None:
        db.session.delete(workout)
        db.session.commit()

    @staticmethod
    def save() -> None:
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        db.session.rollback()

    @staticmethod
    def in_range(user_id: int, start, end):
        return db.session.scalars(select(Workout).where(
            Workout.user_id == user_id, Workout.workout_date >= start,
            Workout.workout_date <= end).order_by(Workout.workout_date)).all()

    @staticmethod
    def recent(user_id: int, limit=5):
        return db.session.scalars(select(Workout).where(Workout.user_id == user_id)
                                  .order_by(Workout.workout_date.desc(),
                                            Workout.workout_id.desc()).limit(limit)).all()

    @staticmethod
    def _filtered(user_id, start=None, end=None, activity=None, keyword=None):
        stmt = select(Workout).where(Workout.user_id == user_id)
        if start:
            stmt = stmt.where(Workout.workout_date >= start)
        if end:
            stmt = stmt.where(Workout.workout_date <= end)
        if activity:
            stmt = stmt.where(Workout.activity_type == activity)
        if keyword:
            like = f"%{keyword.lower()}%"
            ex_match = select(ExerciseEntry.workout_id).where(
                func.lower(ExerciseEntry.exercise_name).like(like))
            stmt = stmt.where(or_(func.lower(Workout.notes).like(like),
                                  Workout.workout_id.in_(ex_match)))
        return stmt

    @classmethod
    def search(cls, user_id, page, page_size, **filters):
        base = cls._filtered(user_id, **filters)
        sub = base.subquery()
        total = db.session.scalar(select(func.count()).select_from(sub)) or 0
        minutes = db.session.scalar(select(func.coalesce(func.sum(sub.c.duration_minutes), 0)))
        items = db.session.scalars(
            base.order_by(Workout.workout_date.desc(), Workout.workout_id.desc())
            .offset((page - 1) * page_size).limit(page_size)).all()
        return items, total, int(minutes or 0)

    @staticmethod
    def count_for_user(user_id: int) -> int:
        return db.session.scalar(select(func.count()).where(Workout.user_id == user_id)) or 0
