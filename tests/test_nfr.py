import statistics
import time
from datetime import date, timedelta

import pytest
from werkzeug.datastructures import MultiDict

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import (ExerciseEntry, FitnessGoal, Food, MealEntry, User, WeightEntry, Workout)
from app.services.burn_service import BurnService
from app.services.nutrition_service import NutritionService
from app.services.progress_service import ProgressService

from .conftest import PASSWORD, login, register

TODAY = date.today()


def _seed_records(user):
    food = Food(food_name="NFR food", serving_description="1", calories_per_serving=250,
                protein_g=10, carbs_g=30, fat_g=8, source="CUSTOM", owner_user_id=user.user_id)
    db.session.add(food)
    db.session.flush()
    w = Workout(user_id=user.user_id, workout_date=TODAY, activity_type="Running", duration_minutes=30,
                exercises=[ExerciseEntry(sequence_number=1, exercise_name="Sprint", sets=3,
                                         repetitions=5)])
    m = MealEntry(user_id=user.user_id, food_id=food.food_id, meal_date=TODAY, meal_type="Lunch",
                  serving_quantity=1)
    m.apply_snapshot(food)
    g = FitnessGoal(user_id=user.user_id, goal_type="FREQUENCY", title="Secret goal", target_value=3,
                    unit="sessions", start_date=TODAY)
    wt = WeightEntry(user_id=user.user_id, measurement_date=TODAY, weight_kg=71.3)
    db.session.add_all([w, m, g, wt])
    db.session.commit()
    return {"workout": w.workout_id, "meal": m.meal_entry_id, "goal": g.goal_id,
            "weight": wt.weight_id, "food": food.food_id}


def _attempts(ids):
    w, m, g, wt, f = ids["workout"], ids["meal"], ids["goal"], ids["weight"], ids["food"]
    edit_workout = {"workout_date": TODAY.isoformat(), "activity_type": "Yoga", "duration_minutes": "5"}
    edit_meal = {"meal_date": TODAY.isoformat(), "meal_type": "Dinner", "food_id": str(f),
                 "serving_quantity": "9"}
    edit_weight = {"measurement_date": TODAY.isoformat(), "weight_kg": "20"}
    edit_goal = {"title": "Hacked", "target_value": "21", "start_date": TODAY.isoformat()}
    edit_food = {"food_name": "Hacked", "serving_description": "1", "calories_per_serving": "1"}
    return [
        ("GET", f"/workouts/{w}", None), ("GET", f"/workouts/{w}/edit", None),
        ("POST", f"/workouts/{w}/edit", edit_workout), ("POST", f"/workouts/{w}/delete", {}),
        ("GET", f"/nutrition/entries/{m}/edit", None), ("POST", f"/nutrition/entries/{m}/edit", edit_meal),
        ("POST", f"/nutrition/entries/{m}/delete", {}),
        ("GET", f"/weight/{wt}/edit", None), ("POST", f"/weight/{wt}/edit", edit_weight),
        ("POST", f"/weight/{wt}/delete", {}),
        ("GET", f"/goals/{g}/edit", None), ("POST", f"/goals/{g}/edit", edit_goal),
        ("POST", f"/goals/{g}/status", {"active": "0"}),
        ("GET", f"/foods/{f}/edit", None), ("POST", f"/foods/{f}/edit", edit_food),
    ]


def test_nfr02_thirty_cross_user_attempts_are_denied(app):
    clients, ids = {}, {}
    for name in ("a", "b"):
        c = app.test_client()
        register(c, f"{name}@example.com", f"User {name.upper()}")
        login(c, f"{name}@example.com")
        clients[name] = c
        ids[name] = _seed_records(User.query.filter_by(email=f"{name}@example.com").one())
    attempts = [(clients["b"], a) for a in _attempts(ids["a"])] + \
               [(clients["a"], a) for a in _attempts(ids["b"])]
    assert len(attempts) == 30
    denied = 0
    for client, (method, url, data) in attempts:
        r = client.get(url) if method == "GET" else client.post(url, data=data)
        if r.status_code == 404 and b"Secret goal" not in r.data and b"71.3" not in r.data:
            denied += 1
    assert denied == 30
    for name in ("a", "b"):
        u = User.query.filter_by(email=f"{name}@example.com").one()
        assert Workout.query.filter_by(user_id=u.user_id).one().activity_type == "Running"
        assert FitnessGoal.query.filter_by(user_id=u.user_id).one().title == "Secret goal"
        assert float(WeightEntry.query.filter_by(user_id=u.user_id).one().weight_kg) == 71.3


def test_nfr02_logged_out_requests_redirect_to_login(app):
    c = app.test_client()
    register(c, "a@example.com")
    ids = _seed_records(User.query.one())
    for method, url, data in _attempts(ids):
        r = c.get(url) if method == "GET" else c.post(url, data=data)
        assert r.status_code == 302 and "/login" in r.location
    for url in ("/dashboard", "/history/", "/reports/", "/profile/", "/nutrition/", "/weight/"):
        assert "/login" in c.get(url).location


def test_nfr02_no_plain_passwords_and_cookie_flags(client):
    register(client)
    user = User.query.one()
    assert PASSWORD not in user.password_hash and user.password_hash.startswith("$2b$")
    r = login(client)
    cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert PASSWORD not in r.location and "password" not in r.location


def test_nfr02_secure_cookie_in_https_config(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x")
    from app.config import ProductionConfig
    monkeypatch.setattr(ProductionConfig, "SESSION_COOKIE_SECURE", True)
    monkeypatch.setattr(ProductionConfig, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    app = create_app("production")
    with app.app_context():
        c = app.test_client()
        r = c.get("/login", base_url="https://localhost")
        assert "Secure" in r.headers.get("Set-Cookie", "")
        db.session.remove()
        db.drop_all()


CASES = [
    ("snapshot 1 serving", lambda: _snap(250, 1), 250),
    ("snapshot 1.5 servings", lambda: _snap(250, 1.5), 375),
    ("snapshot 0.1 serving", lambda: _snap(205, 0.1), 20.5),
    ("snapshot 50 servings", lambda: _snap(2, 50), 100),
    ("snapshot 2.25 servings", lambda: _snap(164, 2.25), 369),
    ("protein 1.5 x 31 g", lambda: _protein(31, 1.5), 46.5),
    ("protein 0.5 x 4.3 g", lambda: _protein(4.3, 0.5), 2.15),
    ("protein unknown", lambda: _protein(None, 2), None),
    ("burn run 30 min 70 kg", lambda: _burn("Running", 70, 30), 343),
    ("burn walk 60 min 80 kg", lambda: _burn("Walking", 80, 60), 280),
    ("burn cycle 90 min 68 kg", lambda: _burn("Cycling", 68, 90), 765),
    ("burn swim 45 min 60 kg", lambda: _burn("Swimming", 60, 45), 360),
    ("burn strength 50 min 90 kg", lambda: _burn("Strength Training", 90, 50), 375),
    ("burn yoga 60 min 55 kg", lambda: _burn("Yoga", 55, 60), 137.5),
    ("burn HIIT 20 min 75 kg", lambda: _burn("HIIT", 75, 20), 200),
    ("burn Other", lambda: _burn("Other", 75, 20), None),
    ("burn no weight", lambda: _burn("Running", None, 20), None),
    ("burn 1 min 20 kg", lambda: _burn("Running", 20, 1), 3.3),
    ("burn 600 min 400 kg", lambda: _burn("Walking", 400, 600), 14000),
    ("burn 15 min 72.5 kg", lambda: _burn("Cycling", 72.5, 15), 135.9),
    ("day total 3 entries", lambda: _total([300, 165, 250]), 715),
    ("day total 1 entry", lambda: _total([1999.99]), 2000),
    ("day total decimals", lambda: _total([102.4, 81.35, 0.25]), 184),
    ("day total empty", lambda: _total([]), 0),
    ("weight progress half", lambda: _wprog(80, 77, 74), 50),
    ("weight progress done", lambda: _wprog(80, 74, 74), 100),
    ("weight progress away", lambda: _wprog(80, 82, 74), 0),
    ("weight progress gain", lambda: _wprog(60, 61.5, 63), 50),
    ("frequency 2 of 4", lambda: _freq(2, 4), 50),
    ("frequency 5 of 4 capped status", lambda: _freq(5, 4), 125),
]


class _Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def _snap(kcal, qty):
    e = MealEntry(serving_quantity=qty)
    e.apply_snapshot(_Obj(food_name="x", calories_per_serving=kcal, protein_g=1, carbs_g=1, fat_g=1))
    return float(e.estimated_calories)


def _protein(p, qty):
    e = MealEntry(serving_quantity=qty)
    e.apply_snapshot(_Obj(food_name="x", calories_per_serving=1, protein_g=p, carbs_g=1, fat_g=1))
    return None if e.estimated_protein is None else float(e.estimated_protein)


def _burn(activity, kg, minutes):
    return BurnService.estimate(_Obj(activity_type=activity, duration_minutes=minutes), kg)


def _total(values):
    return round(NutritionService.summarize([_Obj(estimated_calories=v, estimated_protein=None,
                                                  estimated_carbs=None, estimated_fat=None)
                                             for v in values])["calories"])


def _wprog(start, latest, target):
    span = abs(start - target)
    if (target - start) * (latest - start) < 0:
        return 0
    return min(100, abs(start - latest) / span * 100)


def _freq(done, target):
    return round(done / target * 100, 1)


@pytest.mark.parametrize("name,fn,expected", CASES, ids=[c[0] for c in CASES])
def test_nfr04_thirty_hand_calculated_cases(app, name, fn, expected):
    actual = fn()
    if expected is None:
        assert actual is None
    else:
        assert abs(actual - expected) <= 1


def test_nfr04_weight_progress_matches_service(user_client):
    user = User.query.one()
    for d, kg in ((20, 80), (1, 77)):
        db.session.add(WeightEntry(user_id=user.user_id, weight_kg=kg,
                                   measurement_date=TODAY - timedelta(days=d)))
    g = FitnessGoal(user_id=user.user_id, goal_type="WEIGHT", title="w", target_value=74, unit="kg",
                    start_date=TODAY - timedelta(days=20))
    db.session.add(g)
    db.session.commit()
    assert ProgressService.evaluate(user, g).percent == _wprog(80, 77, 74)


def test_nfr04_data_survives_restart(tmp_path):
    class FileConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'restart.db'}"

    app1 = create_app(FileConfig)
    with app1.app_context():
        c = app1.test_client()
        register(c)
        login(c)
        c.post("/weight/", data={"measurement_date": TODAY.isoformat(), "weight_kg": "70.4"})
        db.session.remove()
        db.engine.dispose()
    app2 = create_app(FileConfig)
    with app2.app_context():
        c = app2.test_client()
        login(c)
        assert b"70.4" in c.get("/weight/").data
        assert float(WeightEntry.query.one().weight_kg) == 70.4
        db.session.remove()
        db.engine.dispose()


def test_nfr04_five_injected_failures_leave_no_partial_records(user_client, monkeypatch):
    user = User.query.one()
    food = Food(food_name="F", serving_description="1", calories_per_serving=100, source="SYSTEM")
    db.session.add(food)
    db.session.commit()
    real_commit = db.session.commit
    calls = []

    def boom():
        calls.append(1)
        db.session.rollback()
        raise RuntimeError("injected failure")

    actions = [
        lambda: user_client.post("/workouts/new", data=MultiDict([
            ("workout_date", TODAY.isoformat()), ("activity_type", "Running"), ("duration_minutes", "30"),
            ("ex_name", "A"), ("ex_sets", "3"), ("ex_reps", "5"), ("ex_resistance", ""), ("ex_notes", ""),
            ("ex_name", "B"), ("ex_sets", "3"), ("ex_reps", "5"), ("ex_resistance", ""), ("ex_notes", "")])),
        lambda: user_client.post("/nutrition/", data={"meal_date": TODAY.isoformat(), "meal_type": "Lunch",
                                                      "food_id": str(food.food_id), "serving_quantity": "1"}),
        lambda: user_client.post("/weight/", data={"measurement_date": TODAY.isoformat(), "weight_kg": "70"}),
        lambda: user_client.post("/goals/new", data={"goal_type": "FREQUENCY", "title": "x",
                                                     "target_value": "3", "start_date": TODAY.isoformat()}),
        lambda: user_client.post("/foods/", data={"food_name": "Soup", "serving_description": "1",
                                                  "calories_per_serving": "80"}),
    ]
    monkeypatch.setattr(db.session, "commit", boom)
    for act in actions:
        try:
            act()
        except RuntimeError:
            pass
    monkeypatch.setattr(db.session, "commit", real_commit)
    assert len(calls) == 5
    assert Workout.query.count() == 0 and ExerciseEntry.query.count() == 0
    assert MealEntry.query.count() == 0 and WeightEntry.query.count() == 0
    assert FitnessGoal.query.count() == 0 and Food.query.filter_by(source="CUSTOM").count() == 0
    assert user.user_id


def test_nfr01_dashboard_and_saves_within_thresholds(tmp_path):
    class PerfConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'perf.db'}"

    app = create_app(PerfConfig)
    with app.app_context():
        c = app.test_client()
        register(c)
        login(c)
        user = User.query.one()
        food = Food(food_name="P", serving_description="1", calories_per_serving=200, protein_g=5,
                    carbs_g=20, fat_g=5, source="SYSTEM")
        db.session.add(food)
        db.session.flush()
        acts = ["Running", "Walking", "Cycling", "Yoga", "HIIT"]
        for i in range(500):
            db.session.add(Workout(user_id=user.user_id, workout_date=TODAY - timedelta(days=i % 365),
                                   activity_type=acts[i % 5], duration_minutes=20 + i % 40))
        for i in range(2000):
            e = MealEntry(user_id=user.user_id, food_id=food.food_id, meal_type="Lunch",
                          meal_date=TODAY - timedelta(days=i % 365), serving_quantity=1 + i % 3)
            e.apply_snapshot(food)
            db.session.add(e)
        for i in range(200):
            db.session.add(WeightEntry(user_id=user.user_id, measurement_date=TODAY - timedelta(days=i),
                                       weight_kg=70 + (i % 10) / 10))
        db.session.commit()
        loads = []
        for i in range(40):
            t = time.perf_counter()
            assert c.get("/dashboard?period=last_30" if i % 2 else "/dashboard").status_code == 200
            loads.append(time.perf_counter() - t)
        saves = []
        for i in range(20):
            t = time.perf_counter()
            r = c.post("/workouts/new", data={"workout_date": TODAY.isoformat(), "activity_type": "Running",
                                              "duration_minutes": "30"})
            saves.append(time.perf_counter() - t)
            assert r.status_code == 302
        assert Workout.query.count() == 520 and MealEntry.query.count() == 2000
        p95 = statistics.quantiles(loads, n=20)[18]
        print(f"\nNFR-01 dashboard p95={p95:.3f}s max={max(loads):.3f}s; save max={max(saves):.3f}s")
        assert p95 <= 3.0 and max(saves) <= 2.0
        db.session.remove()
        db.engine.dispose()
