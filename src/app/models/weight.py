from ..extensions import db


class WeightEntry(db.Model):
    __tablename__ = "weight_entries"

    weight_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    measurement_date = db.Column(db.Date, nullable=False)
    weight_kg = db.Column(db.Numeric(4, 1), nullable=False)
    note = db.Column(db.String(200))

    __table_args__ = (
        db.UniqueConstraint("user_id", "measurement_date", name="uq_weight_user_date"),
        db.CheckConstraint("weight_kg BETWEEN 20 AND 400", name="ck_weight_range"),
    )
