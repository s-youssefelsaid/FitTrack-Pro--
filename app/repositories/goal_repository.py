from sqlalchemy import select

from ..extensions import db
from ..models import FitnessGoal


class GoalRepository:
    @staticmethod
    def list_for_user(user_id: int):
        return db.session.scalars(
            select(FitnessGoal).where(FitnessGoal.user_id == user_id)
            .order_by(FitnessGoal.status, FitnessGoal.created_at.desc())
        ).all()

    @staticmethod
    def list_active(user_id: int):
        return db.session.scalars(
            select(FitnessGoal).where(FitnessGoal.user_id == user_id,
                                      FitnessGoal.status == "ACTIVE")
        ).all()

    @staticmethod
    def get_owned(goal_id: int, user_id: int):
        return db.session.scalar(
            select(FitnessGoal).where(FitnessGoal.goal_id == goal_id,
                                      FitnessGoal.user_id == user_id))

    @staticmethod
    def find_active_of_type(user_id: int, goal_type: str, exclude_goal_id=None):
        stmt = select(FitnessGoal).where(FitnessGoal.user_id == user_id,
                                         FitnessGoal.goal_type == goal_type,
                                         FitnessGoal.status == "ACTIVE")
        if exclude_goal_id is not None:
            stmt = stmt.where(FitnessGoal.goal_id != exclude_goal_id)
        return db.session.scalar(stmt)

    @staticmethod
    def add(goal: FitnessGoal) -> FitnessGoal:
        db.session.add(goal)
        db.session.commit()
        return goal

    @staticmethod
    def save() -> None:
        db.session.commit()
