from datetime import UTC, datetime

from ..extensions import db


def _utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


class WorkoutRoutine(db.Model):
    __tablename__ = "workout_routines"

    routine_id = db.Column(db.Integer, primary_key=True)
    owner_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                              nullable=False, index=True)
    title = db.Column(db.String(60), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    description = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    owner = db.relationship("User")
    exercises = db.relationship("RoutineExercise", back_populates="routine",
                                cascade="all, delete-orphan",
                                order_by="RoutineExercise.sequence_number")
    shares = db.relationship("RoutineShare", back_populates="routine", cascade="all, delete-orphan")
    favorites = db.relationship("FavoriteRoutine", back_populates="routine",
                                cascade="all, delete-orphan")

    __table_args__ = (
        db.UniqueConstraint("owner_user_id", "title", name="uq_routine_owner_title"),
        db.CheckConstraint(
            "category IN ('Strength','Cardio','Flexibility','HIIT','Mixed','Other')",
            name="ck_routine_category"),
    )


class RoutineExercise(db.Model):
    __tablename__ = "routine_exercises"

    item_id = db.Column(db.Integer, primary_key=True)
    routine_id = db.Column(db.Integer, db.ForeignKey("workout_routines.routine_id",
                                                     ondelete="CASCADE"), nullable=False, index=True)
    sequence_number = db.Column(db.Integer, nullable=False)
    exercise_name = db.Column(db.String(60), nullable=False)
    target_sets = db.Column(db.Integer, nullable=False)
    target_repetitions = db.Column(db.Integer, nullable=False)
    target_resistance = db.Column(db.Numeric(6, 2))

    routine = db.relationship("WorkoutRoutine", back_populates="exercises")

    __table_args__ = (
        db.CheckConstraint("target_sets BETWEEN 1 AND 20", name="ck_rex_sets"),
        db.CheckConstraint("target_repetitions BETWEEN 1 AND 200", name="ck_rex_reps"),
    )


class RoutineShare(db.Model):
    __tablename__ = "routine_shares"

    share_id = db.Column(db.Integer, primary_key=True)
    routine_id = db.Column(db.Integer, db.ForeignKey("workout_routines.routine_id",
                                                     ondelete="CASCADE"), nullable=False, index=True)
    recipient_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                                  nullable=False, index=True)
    shared_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    revoked_at = db.Column(db.DateTime)

    routine = db.relationship("WorkoutRoutine", back_populates="shares")
    recipient = db.relationship("User")

    @property
    def is_active(self):
        return self.revoked_at is None


class FavoriteRoutine(db.Model):
    __tablename__ = "favorite_routines"

    favorite_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    routine_id = db.Column(db.Integer, db.ForeignKey("workout_routines.routine_id",
                                                     ondelete="CASCADE"), nullable=False)
    saved_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    routine = db.relationship("WorkoutRoutine", back_populates="favorites")

    __table_args__ = (db.UniqueConstraint("user_id", "routine_id", name="uq_favorite"),)
