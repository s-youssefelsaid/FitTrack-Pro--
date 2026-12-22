from ..extensions import db


class Workout(db.Model):
    __tablename__ = "workouts"

    workout_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    workout_date = db.Column(db.Date, nullable=False, index=True)
    activity_type = db.Column(db.String(20), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.String(500))
    routine_id = db.Column(db.Integer, db.ForeignKey("workout_routines.routine_id",
                                                     ondelete="SET NULL"), index=True)

    exercises = db.relationship(
        "ExerciseEntry", back_populates="workout", cascade="all, delete-orphan",
        order_by="ExerciseEntry.sequence_number", passive_deletes=True,
    )

    __table_args__ = (
        db.CheckConstraint("duration_minutes BETWEEN 1 AND 600", name="ck_workout_duration"),
    )


class ExerciseEntry(db.Model):
    __tablename__ = "exercise_entries"

    exercise_id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey("workouts.workout_id", ondelete="CASCADE"),
                           nullable=False, index=True)
    sequence_number = db.Column(db.Integer, nullable=False)
    exercise_name = db.Column(db.String(60), nullable=False)
    sets = db.Column(db.Integer, nullable=False)
    repetitions = db.Column(db.Integer, nullable=False)
    resistance = db.Column(db.Numeric(6, 2))
    notes = db.Column(db.String(200))

    workout = db.relationship("Workout", back_populates="exercises")

    __table_args__ = (
        db.CheckConstraint("sets BETWEEN 1 AND 20", name="ck_ex_sets"),
        db.CheckConstraint("repetitions BETWEEN 1 AND 200", name="ck_ex_reps"),
        db.CheckConstraint("resistance IS NULL OR resistance BETWEEN 0 AND 1000", name="ck_ex_res"),
    )

    @property
    def volume(self):
        if self.resistance is None:
            return None
        return round(self.sets * self.repetitions * float(self.resistance), 2)
