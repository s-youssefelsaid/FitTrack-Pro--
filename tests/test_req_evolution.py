import csv
import io
from datetime import date, timedelta

import pytest
from werkzeug.datastructures import MultiDict

from app.extensions import db
from app.models import (ExerciseEntry, FitnessGoal, Food, MealEntry, RoutineShare, User, WaterEntry,
                        WeightEntry, Workout, WorkoutRoutine)
from app.services.insight_service import InsightService

from .conftest import PASSWORD, login

TODAY = date.today()


@pytest.fixture
def user(user_client):
    return User.query.one()


def add_workout(user, day, activity="Strength Training", minutes=45, exercises=()):
    w = Workout(user_id=user.user_id, workout_date=day, activity_type=activity, duration_minutes=minutes,
                exercises=[ExerciseEntry(sequence_number=i, exercise_name=n, sets=s, repetitions=r,
                                         resistance=res) for i, (n, s, r, res) in enumerate(exercises, 1)])
    db.session.add(w)
    db.session.commit()
    return w


def test_fr25_water_log_total_and_target(user, user_client):
    for amount in ("250", "500", "750"):
        assert user_client.post("/water/", data={"entry_date": TODAY.isoformat(),
                                                 "amount_ml": amount}).status_code == 302
    user_client.post("/water/target", data={"water_target_ml": "2000"})
    page = user_client.get("/water/").data
    assert b"1500" in page and b"75.0% of 2000 ml" in page and b"500 ml to go" in page


def test_fr25_water_validation_and_owner_only(two_users):
    a, b = two_users
    assert a.post("/water/", data={"entry_date": TODAY.isoformat(), "amount_ml": "20"}).status_code == 400
    future = (TODAY + timedelta(days=1)).isoformat()
    assert a.post("/water/", data={"entry_date": future, "amount_ml": "300"}).status_code == 400
    a.post("/water/", data={"entry_date": TODAY.isoformat(), "amount_ml": "300"})
    wid = WaterEntry.query.one().water_id
    assert b.post(f"/water/{wid}/delete").status_code == 404
    a.post(f"/water/{wid}/delete")
    assert WaterEntry.query.count() == 0


def test_fr26_csv_export_contains_only_own_rows(two_users):
    a, b = two_users
    ua = User.query.filter_by(email="a@example.com").one()
    ub = User.query.filter_by(email="b@example.com").one()
    add_workout(ua, TODAY, exercises=[("Squat", 4, 8, 60), ("Plank", 3, 1, None)])
    add_workout(ub, TODAY, activity="Yoga", minutes=30)
    db.session.add(WeightEntry(user_id=ua.user_id, measurement_date=TODAY, weight_kg=72.5))
    db.session.commit()
    r = a.get("/account/export/workouts.csv")
    assert r.mimetype == "text/csv" and "attachment" in r.headers["Content-Disposition"]
    rows = list(csv.reader(io.StringIO(r.data.decode())))
    assert rows[0][:3] == ["date", "activity", "duration_minutes"]
    assert [row[5] for row in rows[1:]] == ["Squat", "Plank"] and all(row[1] != "Yoga" for row in rows[1:])
    weights = list(csv.reader(io.StringIO(a.get("/account/export/weights.csv").data.decode())))
    assert weights[1][:2] == [TODAY.isoformat(), "72.5"]
    assert b.get("/account/export/unknown.csv").status_code == 404


def test_fr27_personal_records_per_exercise(user, user_client):
    add_workout(user, TODAY - timedelta(days=10), exercises=[("Squat", 3, 10, 60), ("Push-up", 3, 20, None)])
    add_workout(user, TODAY - timedelta(days=3), exercises=[("squat ", 5, 5, 80), ("Push-up", 2, 25, None)])
    add_workout(user, TODAY, activity="Running", minutes=50)
    records = {r["exercise"].lower(): r for r in InsightService.personal_records(user)}
    squat = records["squat"]
    assert squat["sessions"] == 2 and squat["max_resistance"] == 80
    assert squat["max_volume"] == 2000 and squat["max_volume_date"] == TODAY - timedelta(days=3)
    assert squat["max_reps"] == 10
    pushup = records["push-up"]
    assert pushup["max_resistance"] is None and pushup["max_reps"] == 25
    longest = {row["activity"]: row["minutes"] for row in InsightService.longest_by_activity(user)}
    assert longest == {"Running": 50, "Strength Training": 45}
    assert b"Best per exercise" in user_client.get("/records/").data


def test_fr28_workout_streaks(user, user_client):
    assert InsightService.streaks(user, TODAY) == {"current": 0, "longest": 0, "last": None}
    for d in (12, 11, 10, 9, 5, 2, 1, 1):
        add_workout(user, TODAY - timedelta(days=d))
    s = InsightService.streaks(user, TODAY)
    assert s["current"] == 2 and s["longest"] == 4 and s["last"] == TODAY - timedelta(days=1)
    assert InsightService.streaks(user, TODAY + timedelta(days=2))["current"] == 0
    assert b"Streak: 2 day(s)" in user_client.get("/dashboard").data


def test_fr29_delete_account_requires_password_and_word(user_client):
    r = user_client.post("/account/delete", data={"password": "wrong", "confirm": "DELETE"})
    assert r.status_code == 400 and b"Password is incorrect" in r.data
    r = user_client.post("/account/delete", data={"password": PASSWORD, "confirm": "delete"})
    assert r.status_code == 400 and User.query.count() == 1


def test_fr29_delete_account_removes_all_owned_data(app, two_users):
    a, b = two_users
    ua = User.query.filter_by(email="a@example.com").one()
    add_workout(ua, TODAY, exercises=[("Squat", 3, 5, 50)])
    food = Food(food_name="Mine", serving_description="1", calories_per_serving=100, source="CUSTOM",
                owner_user_id=ua.user_id)
    db.session.add(food)
    db.session.flush()
    meal = MealEntry(user_id=ua.user_id, food_id=food.food_id, meal_date=TODAY, meal_type="Lunch",
                     serving_quantity=1)
    meal.apply_snapshot(food)
    db.session.add_all([meal, WeightEntry(user_id=ua.user_id, measurement_date=TODAY, weight_kg=70),
                        WaterEntry(user_id=ua.user_id, entry_date=TODAY, amount_ml=300),
                        FitnessGoal(user_id=ua.user_id, goal_type="FREQUENCY", title="g", target_value=3,
                                    unit="sessions", start_date=TODAY)])
    db.session.commit()
    data = MultiDict([("title", "Shared one"), ("category", "Strength"), ("ex_name", "Row"), ("ex_sets", "3"),
                      ("ex_reps", "10"), ("ex_resistance", "")])
    a.post("/routines/new", data=data)
    rid = WorkoutRoutine.query.one().routine_id
    a.post(f"/routines/{rid}/share", data={"email": "b@example.com"})
    b.post(f"/routines/{rid}/favorite")
    r = a.post("/account/delete", data={"password": PASSWORD, "confirm": "DELETE"})
    assert r.status_code == 302 and "/login" in r.location
    assert User.query.filter_by(email="a@example.com").count() == 0
    for model in (Workout, ExerciseEntry, MealEntry, WeightEntry, WaterEntry, FitnessGoal, WorkoutRoutine,
                  RoutineShare):
        assert model.query.count() == 0, model.__name__
    assert Food.query.filter_by(source="CUSTOM").count() == 0
    assert b.get(f"/routines/{rid}").status_code == 404
    assert b.get("/dashboard").status_code == 200
    assert b"Incorrect email or password" in login(a).data
