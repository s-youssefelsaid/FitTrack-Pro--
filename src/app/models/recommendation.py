from datetime import UTC, datetime

from ..extensions import db


def _utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


class SmartRecommendation(db.Model):
    __tablename__ = "smart_recommendations"

    recommendation_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    rule_id = db.Column(db.String(5), nullable=False)
    message = db.Column(db.String(300), nullable=False)
    explanation = db.Column(db.String(600), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    status = db.Column(db.String(9), nullable=False, default="ACTIVE")
    dismissed_at = db.Column(db.DateTime)
    goal_id = db.Column(db.Integer, db.ForeignKey("fitness_goals.goal_id", ondelete="SET NULL"))
    routine_id = db.Column(db.Integer, db.ForeignKey("workout_routines.routine_id",
                                                     ondelete="SET NULL"))

    __table_args__ = (
        db.CheckConstraint("rule_id IN ('SR-01','SR-02','SR-03','SR-04')", name="ck_rec_rule"),
        db.CheckConstraint("status IN ('ACTIVE','DISMISSED')", name="ck_rec_status"),
    )
