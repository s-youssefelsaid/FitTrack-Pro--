import json
import os
import sys
from datetime import date, time, timedelta

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from app import create_app
from app.extensions import db
from app.models import (ExerciseEntry, FitnessGoal, Food, MealEntry, Reminder, RoutineExercise,
                        RoutineShare, User, WaterEntry, WeightEntry, Workout, WorkoutRoutine)

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO_PASSWORD = "Fittrack123"


def seed_foods():
    if db.session.query(Food).filter_by(source="SYSTEM").count():
        return
    with open(os.path.join(HERE, "seed_data", "foods.json"), encoding="utf-8") as fh:
        for row in json.load(fh):
            db.session.add(Food(source="SYSTEM", owner_user_id=None, **row))
    db.session.commit()


def make_user(name, email, height, category):
    user = User(full_name=name, email=email, height_cm=height, preferred_routine_category=category,
                registration_date=date.today() - timedelta(days=30))
    user.set_password(DEMO_PASSWORD)
    db.session.add(user)
    db.session.flush()
    return user


def seed_demo():
    if db.session.query(User).filter_by(email="mona@example.com").first():
        return
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    mona = make_user("Mona Adel", "mona@example.com", 165, "Cardio")
    omar = make_user("Omar Khaled", "omar@example.com", 180, "Strength")

    db.session.add_all([
        FitnessGoal(user_id=mona.user_id, goal_type="FREQUENCY", title="Train 4 times a week",
                    target_value=4, unit="sessions", start_date=today - timedelta(days=21)),
        FitnessGoal(user_id=mona.user_id, goal_type="CALORIES", title="Stay near 1,900 kcal",
                    target_value=1900, unit="kcal", start_date=today - timedelta(days=14)),
        FitnessGoal(user_id=mona.user_id, goal_type="WEIGHT", title="Reach 62 kg",
                    target_value=62, unit="kg", start_date=today - timedelta(days=28),
                    end_date=today + timedelta(days=60)),
        FitnessGoal(user_id=mona.user_id, goal_type="DURATION", title="150 minutes weekly",
                    target_value=150, unit="minutes", start_date=today - timedelta(days=60),
                    status="INACTIVE"),
        FitnessGoal(user_id=omar.user_id, goal_type="DURATION", title="200 minutes weekly",
                    target_value=200, unit="minutes", start_date=today - timedelta(days=10)),
    ])

    for i, kg in enumerate([66.0, 65.6, 65.1, 64.8, 64.5]):
        db.session.add(WeightEntry(user_id=mona.user_id, weight_kg=kg,
                                   measurement_date=today - timedelta(days=28 - i * 7)))
    db.session.add(WeightEntry(user_id=omar.user_id, weight_kg=82.4, measurement_date=today))

    plan = [(21, "Running", 35, "Easy 5 km"), (18, "Yoga", 45, None), (14, "Cycling", 50, None),
            (12, "Strength Training", 60, "Upper body"), (9, "Running", 30, "Intervals"),
            (7, "HIIT", 25, None), (4, "Swimming", 40, None)]
    for days_ago, act, mins, notes in plan:
        db.session.add(Workout(user_id=mona.user_id, activity_type=act, duration_minutes=mins,
                               notes=notes, workout_date=today - timedelta(days=days_ago)))
    this_week = [d for d in range(today.weekday() + 1)][:3]
    for i, offset in enumerate(this_week):
        w = Workout(user_id=mona.user_id, workout_date=monday + timedelta(days=offset),
                    activity_type="Strength Training" if i == 0 else "Running",
                    duration_minutes=55 if i == 0 else 30,
                    notes="Leg day" if i == 0 else "Morning run")
        if i == 0:
            w.exercises = [
                ExerciseEntry(sequence_number=1, exercise_name="Squat", sets=4, repetitions=8,
                              resistance=40),
                ExerciseEntry(sequence_number=2, exercise_name="Lunges", sets=3, repetitions=12,
                              resistance=None, notes="Body weight"),
                ExerciseEntry(sequence_number=3, exercise_name="Leg press", sets=3,
                              repetitions=10, resistance=80),
            ]
        db.session.add(w)
    db.session.add(Workout(user_id=omar.user_id, workout_date=today, activity_type="Cycling",
                           duration_minutes=45))

    foods = {f.food_name: f for f in db.session.query(Food).filter_by(source="SYSTEM")}
    menu = [("Breakfast", "Oats, dry", 1), ("Breakfast", "Banana", 1),
            ("Lunch", "White rice, cooked", 2), ("Lunch", "Grilled chicken breast", 2),
            ("Snack", "Greek yogurt, plain", 1), ("Dinner", "Baladi bread", 1),
            ("Dinner", "Ful medames", 1), ("Snack", "Almonds", 1)]
    for days_ago in range(0, 6):
        for meal_type, food_name, qty in menu[: 8 - (days_ago % 3)]:
            e = MealEntry(user_id=mona.user_id, food_id=foods[food_name].food_id,
                          meal_date=today - timedelta(days=days_ago), meal_type=meal_type,
                          serving_quantity=qty)
            e.apply_snapshot(foods[food_name])
            db.session.add(e)

    custom = Food(food_name="Mum's lentil soup", serving_description="1 bowl (300 g)",
                  calories_per_serving=240, protein_g=14, carbs_g=None, fat_g=6,
                  source="CUSTOM", owner_user_id=mona.user_id)
    db.session.add(custom)
    db.session.commit()


def seed_routines():
    mona = db.session.query(User).filter_by(email="mona@example.com").first()
    omar = db.session.query(User).filter_by(email="omar@example.com").first()
    if mona is None or db.session.query(WorkoutRoutine).count():
        return

    def routine(owner, title, category, items, description=None):
        r = WorkoutRoutine(owner_user_id=owner.user_id, title=title, category=category,
                           description=description,
                           exercises=[RoutineExercise(sequence_number=i, exercise_name=n, target_sets=s,
                                                      target_repetitions=rp, target_resistance=w)
                                      for i, (n, s, rp, w) in enumerate(items, start=1)])
        db.session.add(r)
        return r

    routine(mona, "Leg day", "Strength", [("Squat", 4, 8, 40), ("Lunges", 3, 12, None),
                                          ("Leg press", 3, 10, 80)], "Lower body strength.")
    routine(mona, "Easy cardio", "Cardio", [("Treadmill walk", 1, 1, None), ("Bike", 1, 1, None)])
    full_body = [("Push-up", 3, 15, None), ("Deadlift", 3, 5, 90), ("Plank", 3, 1, None)]
    full = routine(omar, "Full body 45", "Mixed", full_body, "Omar's go-to session.")
    db.session.flush()
    db.session.add(RoutineShare(routine_id=full.routine_id, recipient_user_id=mona.user_id))
    db.session.add(Reminder(user_id=mona.user_id, reminder_type="WORKOUT", reminder_time=time(18, 0),
                            days_of_week="0,2,4", label="Evening session"))
    db.session.add(Reminder(user_id=mona.user_id, reminder_type="MEAL", reminder_time=time(13, 0),
                            days_of_week="0,1,2,3,4,5,6", label="Log lunch"))
    db.session.commit()


def seed_water():
    mona = db.session.query(User).filter_by(email="mona@example.com").first()
    if mona is None or db.session.query(WaterEntry).count():
        return
    mona.water_target_ml = 2000
    today = date.today()
    for days_ago, amounts in ((0, (500, 250)), (1, (750, 500, 500)), (2, (500, 500, 250, 750))):
        for ml in amounts:
            db.session.add(WaterEntry(user_id=mona.user_id, entry_date=today - timedelta(days=days_ago),
                                      amount_ml=ml))
    db.session.commit()


def seed_all(reset=False):
    if reset:
        db.drop_all()
        db.create_all()
    seed_foods()
    seed_demo()
    seed_routines()
    seed_water()


def main():
    app = create_app()
    with app.app_context():
        seed_all(reset="--reset" in sys.argv)
        print("Seed complete. Demo logins: mona@example.com / omar@example.com, "
              f"password {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
