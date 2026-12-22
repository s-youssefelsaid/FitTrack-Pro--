from sqlalchemy import delete, or_, select

from ..extensions import db
from ..models import (ExerciseEntry, FavoriteRoutine, FitnessGoal, Food, MealEntry, Reminder,
                      RoutineExercise, RoutineShare, SmartRecommendation, User, WaterEntry, WeightEntry,
                      Workout, WorkoutRoutine)
from .base import BaseRepository


class AccountRepository(BaseRepository):
    model = User
    id_column = "user_id"

    @staticmethod
    def delete_everything(user_id: int) -> None:
        workouts = select(Workout.workout_id).where(Workout.user_id == user_id)
        routines = select(WorkoutRoutine.routine_id).where(WorkoutRoutine.owner_user_id == user_id)
        try:
            db.session.execute(delete(ExerciseEntry).where(ExerciseEntry.workout_id.in_(workouts)))
            db.session.execute(delete(Workout).where(Workout.user_id == user_id))
            db.session.execute(delete(MealEntry).where(MealEntry.user_id == user_id))
            db.session.execute(delete(Food).where(Food.owner_user_id == user_id))
            db.session.execute(delete(WeightEntry).where(WeightEntry.user_id == user_id))
            db.session.execute(delete(WaterEntry).where(WaterEntry.user_id == user_id))
            db.session.execute(delete(SmartRecommendation).where(SmartRecommendation.user_id == user_id))
            db.session.execute(delete(FitnessGoal).where(FitnessGoal.user_id == user_id))
            db.session.execute(delete(Reminder).where(Reminder.user_id == user_id))
            db.session.execute(delete(FavoriteRoutine).where(or_(FavoriteRoutine.user_id == user_id,
                                                                 FavoriteRoutine.routine_id.in_(routines))))
            db.session.execute(delete(RoutineShare).where(or_(RoutineShare.recipient_user_id == user_id,
                                                              RoutineShare.routine_id.in_(routines))))
            db.session.execute(delete(SmartRecommendation)
                               .where(SmartRecommendation.routine_id.in_(routines)))
            db.session.execute(delete(RoutineExercise).where(RoutineExercise.routine_id.in_(routines)))
            db.session.execute(delete(WorkoutRoutine).where(WorkoutRoutine.owner_user_id == user_id))
            db.session.execute(delete(User).where(User.user_id == user_id))
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
