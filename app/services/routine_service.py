from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from .. import config as c
from ..models import FavoriteRoutine, RoutineExercise, RoutineShare, User, WorkoutRoutine
from ..repositories.routine_repository import (FavoriteRepository, RoutineRepository,
                                               ShareRepository)
from ..repositories.user_repository import UserRepository
from .errors import ConflictError, NotFoundError, ServiceError, ValidationError
from .validator import InputValidator
from .workout_service import WorkoutService


def _now():
    return datetime.now(UTC).replace(tzinfo=None)


class RoutineService:
    @staticmethod
    def _validate(user: User, form, exclude_id=None):
        v = InputValidator()
        title = v.text("title", form.get("title"), min_len=c.ROUTINE_TITLE_MIN,
                       max_len=c.ROUTINE_TITLE_MAX, label="Title")
        category = v.choice("category", form.get("category"), c.ROUTINE_CATEGORIES, label="Category")
        description = v.text("description", form.get("description"), required=False,
                             max_len=c.ROUTINE_DESCRIPTION_MAX, label="Description")
        rows = WorkoutService.parse_exercises(form)
        if len(rows) < c.ROUTINE_EXERCISES_MIN:
            v.fail("exercises", "Add at least one exercise.")
        elif len(rows) > c.ROUTINE_EXERCISES_MAX:
            v.fail("exercises", f"A routine can have at most {c.ROUTINE_EXERCISES_MAX} exercises.")
        exercises = []
        for i, r in enumerate(rows, start=1):
            ev = InputValidator()
            name = ev.text("name", r["name"], max_len=c.EXERCISE_NAME_MAX, label="Exercise name")
            sets = ev.number("sets", r["sets"], lo=c.SETS_MIN, hi=c.SETS_MAX, integer=True,
                             label="Target sets")
            reps = ev.number("reps", r["reps"], lo=c.REPS_MIN, hi=c.REPS_MAX, integer=True,
                             label="Target repetitions")
            res = ev.number("resistance", r["resistance"], lo=c.RESISTANCE_MIN, hi=c.RESISTANCE_MAX,
                            required=False, decimals=2, label="Target resistance (kg)")
            for field, msg in ev.errors.items():
                v.fail(f"exercise_{i}_{field}", f"Exercise {i}: {msg}")
            exercises.append(dict(sequence_number=i, exercise_name=name, target_sets=sets,
                                  target_repetitions=reps, target_resistance=res))
        if title and "title" not in v.errors and RoutineRepository.title_exists(
                user.user_id, title, exclude_id):
            v.fail("title", "You already have a routine with this title.")
        if not v.ok:
            raise ValidationError(v.errors)
        return title, category, description, exercises

    @classmethod
    def create(cls, user: User, form) -> WorkoutRoutine:
        title, category, description, exercises = cls._validate(user, form)
        routine = WorkoutRoutine(owner_user_id=user.user_id, title=title, category=category,
                                 description=description,
                                 exercises=[RoutineExercise(**e) for e in exercises])
        try:
            return RoutineRepository.add(routine)
        except IntegrityError:
            RoutineRepository.rollback()
            raise ValidationError({"title": "You already have a routine with this title."})

    @staticmethod
    def get_owned(user: User, routine_id: int) -> WorkoutRoutine:
        routine = RoutineRepository.get_owned(routine_id, user.user_id)
        if routine is None:
            raise NotFoundError("Routine not found.")
        return routine

    @staticmethod
    def get_visible(user: User, routine_id: int) -> WorkoutRoutine:
        routine = RoutineRepository.get_visible(routine_id, user.user_id)
        if routine is None:
            raise NotFoundError("This routine is no longer available.")
        return routine

    @classmethod
    def update(cls, user: User, routine_id: int, form) -> WorkoutRoutine:
        routine = cls.get_owned(user, routine_id)
        title, category, description, exercises = cls._validate(user, form, routine.routine_id)
        routine.title, routine.category, routine.description = title, category, description
        routine.exercises.clear()
        routine.exercises.extend(RoutineExercise(**e) for e in exercises)
        try:
            RoutineRepository.save()
        except Exception as exc:
            RoutineRepository.rollback()
            raise ServiceError("The routine could not be saved. Please try again.") from exc
        return routine

    @classmethod
    def delete(cls, user: User, routine_id: int) -> None:
        RoutineRepository.delete(cls.get_owned(user, routine_id))

    @staticmethod
    def list_owned(user: User, args):
        v = InputValidator()
        category = v.choice("category", args.get("category"), c.ROUTINE_CATEGORIES, required=False)
        sort = args.get("sort") if args.get("sort") in ("title", "category", "newest") else "title"
        title = (args.get("q") or "").strip()[:60] or None
        return RoutineRepository.list_owned(user.user_id, title, category, sort)

    @staticmethod
    def as_workout_rows(routine: WorkoutRoutine):
        return [{"name": e.exercise_name, "sets": e.target_sets, "reps": e.target_repetitions,
                 "resistance": "" if e.target_resistance is None else f"{float(e.target_resistance):g}",
                 "notes": ""} for e in routine.exercises]


class FavoriteService:
    @staticmethod
    def toggle(user: User, routine_id: int) -> bool:
        routine = RoutineService.get_visible(user, routine_id)
        fav = FavoriteRepository.get(user.user_id, routine.routine_id)
        if fav:
            FavoriteRepository.delete(fav)
            return False
        try:
            FavoriteRepository.add(FavoriteRoutine(user_id=user.user_id, routine_id=routine.routine_id))
        except IntegrityError:
            RoutineRepository.rollback()
        return True

    @staticmethod
    def list_visible(user: User, category=None):
        visible = {r.routine_id for r in RoutineRepository.list_visible(user.user_id)}
        removed = 0
        kept = []
        for fav in FavoriteRepository.list_for_user(user.user_id):
            if fav.routine_id not in visible:
                FavoriteRepository.delete(fav, commit=False)
                removed += 1
            elif not category or fav.routine.category == category:
                kept.append(fav.routine)
        if removed:
            FavoriteRepository.save()
        return kept, removed

    @staticmethod
    def ids(user: User) -> set:
        return FavoriteRepository.routine_ids(user.user_id)


class SharingService:
    @staticmethod
    def share(user: User, routine_id: int, email: str) -> RoutineShare:
        routine = RoutineService.get_owned(user, routine_id)
        v = InputValidator()
        email = v.email("email", email)
        if not v.ok:
            raise ValidationError(v.errors)
        recipient = UserRepository.find_by_email(email)
        if recipient is None:
            raise ValidationError({"email": "There is no registered user with that email."})
        if recipient.user_id == user.user_id:
            raise ValidationError({"email": "You cannot share a routine with yourself."})
        if ShareRepository.active_for(routine.routine_id, recipient.user_id):
            raise ConflictError(f"This routine is already shared with {recipient.email}.")
        return ShareRepository.add(RoutineShare(routine_id=routine.routine_id,
                                                recipient_user_id=recipient.user_id))

    @staticmethod
    def revoke(user: User, routine_id: int, share_id: int) -> None:
        routine = RoutineService.get_owned(user, routine_id)
        share = ShareRepository.get_for_routine(share_id, routine.routine_id)
        if share is None:
            raise NotFoundError("Share not found.")
        if share.revoked_at is not None:
            return
        share.revoked_at = _now()
        fav = FavoriteRepository.get(share.recipient_user_id, routine.routine_id)
        if fav:
            FavoriteRepository.delete(fav, commit=False)
        ShareRepository.save()

    @staticmethod
    def shares_for(user: User, routine_id: int):
        routine = RoutineService.get_owned(user, routine_id)
        return routine, ShareRepository.list_for_routine(routine.routine_id)

    @staticmethod
    def shared_with(user: User):
        return RoutineRepository.list_shared_with(user.user_id)

    @staticmethod
    def copy(user: User, routine_id: int) -> WorkoutRoutine:
        original = RoutineRepository.get_visible(routine_id, user.user_id)
        if original is None or original.owner_user_id == user.user_id:
            raise NotFoundError("This routine is no longer available.")
        base = original.title[: c.ROUTINE_TITLE_MAX - 10]
        title, n = f"{base} (copy)", 2
        while RoutineRepository.title_exists(user.user_id, title):
            title, n = f"{base} (copy {n})", n + 1
        copy = WorkoutRoutine(owner_user_id=user.user_id, title=title, category=original.category,
                              description=original.description,
                              exercises=[RoutineExercise(sequence_number=e.sequence_number,
                                                         exercise_name=e.exercise_name,
                                                         target_sets=e.target_sets,
                                                         target_repetitions=e.target_repetitions,
                                                         target_resistance=e.target_resistance)
                                         for e in original.exercises])
        return RoutineRepository.add(copy)
