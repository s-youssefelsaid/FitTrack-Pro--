from datetime import UTC, datetime

from ..config import GOAL_TYPES
from ..extensions import db


def _utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


class FitnessGoal(db.Model):
    __tablename__ = "fitness_goals"

    goal_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    goal_type = db.Column(db.String(12), nullable=False)
    title = db.Column(db.String(80), nullable=False)
    target_value = db.Column(db.Numeric(8, 1), nullable=False)
    unit = db.Column(db.String(10), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(8), nullable=False, default="ACTIVE")
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    __table_args__ = (
        db.CheckConstraint("goal_type IN ('CALORIES','FREQUENCY','DURATION','WEIGHT')",
                           name="ck_goal_type"),
        db.CheckConstraint("status IN ('ACTIVE','INACTIVE')", name="ck_goal_status"),
        db.CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_goal_dates"),
    )

    @property
    def type_label(self) -> str:
        return GOAL_TYPES[self.goal_type]["label"]

    @property
    def is_active(self) -> bool:
        return self.status == "ACTIVE"
