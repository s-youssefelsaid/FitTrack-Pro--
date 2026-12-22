from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import FitnessGoal, Food, MealEntry, User, WeightEntry, Workout
from app.services.progress_service import ProgressService

TODAY = date.today()


@pytest.fixture
def foods(app):
    rice = Food(food_name="Rice", serving_description="1 cup", calories_per_serving=200,
                protein_g=4, carbs_g=44, fat_g=0.5, source="SYSTEM")
    chicken = Food(food_name="Chicken", serving_description="100 g", calories_per_serving=165,
                   protein_g=31, carbs_g=0, fat_g=3.6, source="SYSTEM")
    bread = Food(food_name="Bread", serving_description="1 loaf", calories_per_serving=250,
                 source="SYSTEM")
    db.session.add_all([rice, chicken, bread])
    db.session.commit()
    return {"rice": rice.food_id, "chicken": chicken.food_id, "bread": bread.food_id}


def meal(client, food_id, qty="1", meal_type="Lunch", day=None):
    return client.post("/nutrition/", data={"meal_date": (day or TODAY).isoformat(),
                                            "meal_type": meal_type, "food_id": str(food_id),
                                            "serving_quantity": qty})


def test_fr11_log_meal_with_snapshot(user_client, foods):
    assert meal(user_client, foods["rice"], "1.5").status_code == 302
    e = MealEntry.query.one()
    assert float(e.estimated_calories) == 300 and float(e.estimated_protein) == 6
    assert e.food_name_snapshot == "Rice"


def test_fr11_validation(user_client, foods):
    assert meal(user_client, foods["rice"], "0").status_code == 400
    assert meal(user_client, foods["rice"], "51").status_code == 400
    assert meal(user_client, foods["rice"], "1.234").status_code == 400
    assert meal(user_client, 9999).status_code == 400
    assert meal(user_client, foods["rice"], day=TODAY + timedelta(days=1)).status_code == 400
    assert MealEntry.query.count() == 0


def test_fr11_edit_delete_owner_only(two_users, foods):
    a, b = two_users
    meal(a, foods["rice"])
    eid = MealEntry.query.one().meal_entry_id
    assert b.post(f"/nutrition/entries/{eid}/delete").status_code == 404
    a.post(f"/nutrition/entries/{eid}/edit", data={"meal_date": TODAY.isoformat(),
                                                   "meal_type": "Dinner", "food_id": foods["rice"],
                                                   "serving_quantity": "2"})
    assert float(MealEntry.query.one().estimated_calories) == 400
    a.post(f"/nutrition/entries/{eid}/delete")
    assert MealEntry.query.count() == 0


def test_fr12_custom_food_private_and_snapshot_kept(two_users):
    a, b = two_users
    r = a.post("/foods/", data={"food_name": "Mum's soup", "serving_description": "1 bowl",
                                "calories_per_serving": "240", "protein_g": "14"})
    assert r.status_code == 302
    food = Food.query.filter_by(source="CUSTOM").one()
    assert food.carbs_g is None
    assert b"Mum&#39;s soup" not in b.get("/nutrition/").data
    assert meal(b, food.food_id).status_code == 400
    meal(a, food.food_id, "2")
    a.post(f"/foods/{food.food_id}/edit", data={"food_name": "Mum's soup",
                                                "serving_description": "1 bowl",
                                                "calories_per_serving": "300"})
    assert float(MealEntry.query.one().estimated_calories) == 480


def test_fr12_duplicate_warning_and_system_food_not_editable(user_client, foods):
    data = {"food_name": "Soup", "serving_description": "1 bowl", "calories_per_serving": "100"}
    user_client.post("/foods/", data=data)
    r = user_client.post("/foods/", data=data)
    assert r.status_code == 409
    user_client.post("/foods/", data=data | {"confirm_duplicate": "1"})
    assert Food.query.filter_by(source="CUSTOM").count() == 2
    assert user_client.get(f"/foods/{foods['rice']}/edit").status_code == 404
    assert user_client.post("/foods/", data=data | {"calories_per_serving": "-5"}).status_code == 400


def test_fr13_totals_flag_incomplete_and_compare_goal(user_client, foods, app):
    user = User.query.one()
    meal(user_client, foods["rice"], "1.5")
    meal(user_client, foods["chicken"], "1")
    meal(user_client, foods["bread"], "1")
    from app.services.nutrition_service import NutritionService
    s = NutritionService.day_summary(user)
    assert s["calories"] == 715
    assert s["macros"]["protein"] == {"value": 37.0, "known": 2, "of": 3, "complete": False}
    page = user_client.get("/nutrition/").data
    assert b"based on 2 of 3 entries" in page
    db.session.add(FitnessGoal(user_id=user.user_id, goal_type="CALORIES", title="c",
                               target_value=2000, unit="kcal", start_date=TODAY))
    db.session.commit()
    s = NutritionService.day_summary(user)
    assert s["goal"]["remaining"] == 1285 and s["goal"]["pct"] == 35.8


def test_fr13_no_meals_message(user_client):
    assert b"No meals logged today" in user_client.get("/nutrition/").data


def _goal(user, gtype, target, start, end=None):
    g = FitnessGoal(user_id=user.user_id, goal_type=gtype, title=gtype, target_value=target,
                    unit="x", start_date=start, end_date=end)
    db.session.add(g)
    db.session.commit()
    return g


def test_fr06_no_data_shows_no_number(user_client):
    user = User.query.one()
    for gtype, t in (("FREQUENCY", 3), ("DURATION", 100), ("CALORIES", 2000), ("WEIGHT", 60)):
        p = ProgressService.evaluate(user, _goal(user, gtype, t, TODAY - timedelta(days=3)))
        assert p.percent is None and p.message


def test_fr06_future_goal(user_client):
    user = User.query.one()
    p = ProgressService.evaluate(user, _goal(user, "FREQUENCY", 3, TODAY + timedelta(days=5)))
    assert p.message.startswith("Starts on")


def test_fr06_frequency_and_duration(user_client):
    user = User.query.one()
    wednesday = TODAY - timedelta(days=TODAY.weekday()) + timedelta(days=2)
    monday = wednesday - timedelta(days=2)
    for d, mins in ((monday, 30), (wednesday, 45)):
        db.session.add(Workout(user_id=user.user_id, workout_date=d, activity_type="Running",
                               duration_minutes=mins))
    db.session.add(Workout(user_id=user.user_id, workout_date=monday - timedelta(days=1),
                           activity_type="Running", duration_minutes=99))
    db.session.commit()
    f = ProgressService.evaluate(user, _goal(user, "FREQUENCY", 4, monday - timedelta(days=30)),
                                 today=wednesday)
    assert f.percent == 50.0 and f.status == "On track"
    d = ProgressService.evaluate(user, _goal(user, "DURATION", 300, monday - timedelta(days=30)),
                                 today=wednesday)
    assert d.percent == 25.0 and d.status == "Behind"
    a = ProgressService.evaluate(user, _goal(user, "FREQUENCY", 2, monday - timedelta(days=30)),
                                 today=wednesday)
    assert a.status == "Achieved"


def test_fr06_calorie_goal(user_client, foods):
    user = User.query.one()
    rice = db.session.get(Food, foods["rice"])
    for days_ago, qty in ((1, 10), (2, 9.25), (3, 7.5)):
        e = MealEntry(user_id=user.user_id, food_id=rice.food_id, meal_type="Lunch",
                      meal_date=TODAY - timedelta(days=days_ago), serving_quantity=qty)
        e.apply_snapshot(rice)
        db.session.add(e)
    db.session.commit()
    p = ProgressService.evaluate(user, _goal(user, "CALORIES", 2000, TODAY - timedelta(days=10)))
    assert p.percent == 66.7 and p.status == "On track"


def test_fr06_weight_goal(user_client):
    user = User.query.one()
    for days_ago, kg in ((20, 80), (10, 78), (1, 77)):
        db.session.add(WeightEntry(user_id=user.user_id, weight_kg=kg,
                                   measurement_date=TODAY - timedelta(days=days_ago)))
    db.session.commit()
    p = ProgressService.evaluate(user, _goal(user, "WEIGHT", 74, TODAY - timedelta(days=20)))
    assert p.percent == 50.0
    p2 = ProgressService.evaluate(user, _goal(user, "WEIGHT", 82, TODAY - timedelta(days=20)))
    assert p2.percent == 0.0


def test_fr06_inactive_goal_not_on_dashboard(user_client):
    user = User.query.one()
    g = _goal(user, "FREQUENCY", 3, TODAY)
    g.status = "INACTIVE"
    db.session.commit()
    assert ProgressService.active_progress(user) == []
