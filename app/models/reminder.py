from ..config import REMINDER_DAYS, REMINDER_TYPES
from ..extensions import db


class Reminder(db.Model):
    __tablename__ = "reminders"

    reminder_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    reminder_type = db.Column(db.String(8), nullable=False)
    reminder_time = db.Column(db.Time, nullable=False)
    days_of_week = db.Column(db.String(13), nullable=False)
    label = db.Column(db.String(40))
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (db.CheckConstraint("reminder_type IN ('WORKOUT','MEAL')",
                                         name="ck_reminder_type"),)

    @property
    def days(self):
        return [int(d) for d in self.days_of_week.split(",") if d != ""]

    @property
    def days_label(self):
        return ", ".join(REMINDER_DAYS[d] for d in self.days)

    @property
    def type_label(self):
        return REMINDER_TYPES[self.reminder_type]
