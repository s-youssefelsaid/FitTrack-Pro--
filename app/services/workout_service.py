from .. import config as c
from ..models import ExerciseEntry, User, Workout
from ..repositories.workout_repository import WorkoutRepository
from .errors import NotFoundError, ServiceError, ValidationError
from .validator import InputValidator


class WorkoutService:
    @staticmethod
    def parse_exercises(form) -> list[dict]:
        get = form.getlist if hasattr(form, "getlist") else (lambda k: form.get(k, []))
        names, sets, reps = get("ex_name"), get("ex_sets"), get("ex_reps")
        res, notes = get("ex_resistance"), get("ex_notes")
        rows = []
        for i in range(len(names)):
            row = {"name": names[i] if i < len(names) else "",
                   "sets": sets[i] if i < len(sets) else "",
                   "reps": reps[i] if i < len(reps) else "",
                   "resistance": res[i] if i < len(res) else "",
                   "notes": notes[i] if i < len(notes) else ""}
            if any((str(val) or "").strip() for val in row.values()):
                rows.append(row)
        return rows

    @staticmethod
    def _validate(form, rows):
        v = InputValidator()
        day = v.date_value("workout_date", form.get("workout_date"), label="Date")
        activity = v.choice("activity_type", form.get("activity_type"), c.ACTIVITY_TYPES,
                            label="Activity type")
        minutes = v.number("duration_minutes", form.get("duration_minutes"),
                           lo=c.DURATION_MIN, hi=c.DURATION_MAX, integer=True,
                           label="Duration (minutes)")
        notes = v.text("notes", form.get("notes"), required=False, max_len=c.NOTES_MAX,
                       label="Notes")
        exercises = []
        for i, r in enumerate(rows, start=1):
            ev = InputValidator()
            name = ev.text("name", r["name"], max_len=c.EXERCISE_NAME_MAX, label="Exercise name")
            sets = ev.number("sets", r["sets"], lo=c.SETS_MIN, hi=c.SETS_MAX, integer=True,
                             label="Sets")
            reps = ev.number("reps", r["reps"], lo=c.REPS_MIN, hi=c.REPS_MAX, integer=True,
                             label="Repetitions")
            resistance = ev.number("resistance", r["resistance"], lo=c.RESISTANCE_MIN,
                                   hi=c.RESISTANCE_MAX, required=False, decimals=2,
                                   label="Resistance (kg)")
            ex_notes = ev.text("notes", r["notes"], required=False, max_len=200, label="Notes")
            for field, msg in ev.errors.items():
                v.fail(f"exercise_{i}_{field}", f"Exercise {i}: {msg}")
            exercises.append(dict(exercise_name=name, sets=sets, repetitions=reps,
                                  resistance=resistance, notes=ex_notes, sequence_number=i))
        if not v.ok:
            raise ValidationError(v.errors)
        return day, activity, minutes, notes, exercises

    @staticmethod
    def _routine_id(user: User, form):
        from ..repositories.routine_repository import RoutineRepository
        raw = (form.get("routine_id") or "").strip()
        if not raw.isdigit():
            return None
        routine = RoutineRepository.get_visible(int(raw), user.user_id)
        return routine.routine_id if routine else None

    @classmethod
    def log_workout(cls, user: User, form) -> Workout:
        rows = cls.parse_exercises(form)
        day, activity, minutes, notes, exercises = cls._validate(form, rows)
        workout = Workout(user_id=user.user_id, workout_date=day, activity_type=activity,
                          duration_minutes=minutes, notes=notes, routine_id=cls._routine_id(user, form),
                          exercises=[ExerciseEntry(**e) for e in exercises])
        try:
            return WorkoutRepository.add(workout)
        except Exception as exc:
            WorkoutRepository.rollback()
            raise ServiceError("The workout could not be saved. Please try again.") from exc

    @staticmethod
    def get_owned(user: User, workout_id: int) -> Workout:
        w = WorkoutRepository.get_owned(workout_id, user.user_id)
        if w is None:
            raise NotFoundError("Workout not found.")
        return w

    @classmethod
    def update_workout(cls, user: User, workout_id: int, form) -> Workout:
        workout = cls.get_owned(user, workout_id)
        rows = cls.parse_exercises(form)
        day, activity, minutes, notes, exercises = cls._validate(form, rows)
        workout.workout_date, workout.activity_type = day, activity
        workout.duration_minutes, workout.notes = minutes, notes
        workout.exercises.clear()
        workout.exercises.extend(ExerciseEntry(**e) for e in exercises)
        try:
            WorkoutRepository.save()
        except Exception as exc:
            WorkoutRepository.rollback()
            raise ServiceError("The workout could not be saved. Please try again.") from exc
        return workout

    @classmethod
    def delete_workout(cls, user: User, workout_id: int) -> None:
        WorkoutRepository.delete(cls.get_owned(user, workout_id))

    @staticmethod
    def recent(user: User, limit=5):
        return WorkoutRepository.recent(user.user_id, limit)
