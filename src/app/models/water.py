from datetime import UTC, datetime

from ..extensions import db


def _utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


class WaterEntry(db.Model):
    __tablename__ = "water_entries"

    water_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    entry_date = db.Column(db.Date, nullable=False, index=True)
    amount_ml = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    __table_args__ = (db.CheckConstraint("amount_ml BETWEEN 50 AND 5000", name="ck_water_amount"),)
