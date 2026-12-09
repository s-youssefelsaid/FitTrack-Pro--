from datetime import date, datetime

import bcrypt
from flask_login import UserMixin

from ..config import FAILED_LOGIN_WINDOW, LOCKOUT_DURATION, MAX_FAILED_LOGINS
from ..extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(60), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    height_cm = db.Column(db.Numeric(5, 1))
    preferred_routine_category = db.Column(db.String(20))
    registration_date = db.Column(db.Date, nullable=False, default=date.today)
    failed_login_count = db.Column(db.Integer, nullable=False, default=0)
    first_failed_at = db.Column(db.DateTime)
    lockout_until = db.Column(db.DateTime)

    def get_id(self):
        return str(self.user_id)

    def set_password(self, raw: str) -> None:
        self.password_hash = bcrypt.hashpw(raw.encode(), bcrypt.gensalt()).decode()

    def verify_password(self, raw: str) -> bool:
        try:
            return bcrypt.checkpw(raw.encode(), self.password_hash.encode())
        except ValueError:
            return False

    def is_locked(self, now: datetime) -> bool:
        return self.lockout_until is not None and now < self.lockout_until

    def record_failed_login(self, now: datetime) -> None:
        if self.first_failed_at is None or now - self.first_failed_at > FAILED_LOGIN_WINDOW:
            self.first_failed_at = now
            self.failed_login_count = 0
        self.failed_login_count += 1
        if self.failed_login_count >= MAX_FAILED_LOGINS:
            self.lockout_until = now + LOCKOUT_DURATION
            self.failed_login_count = 0
            self.first_failed_at = None

    def reset_failed_logins(self) -> None:
        self.failed_login_count = 0
        self.first_failed_at = None
        self.lockout_until = None
