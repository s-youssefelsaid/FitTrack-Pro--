from datetime import date, timedelta

import pytest
from werkzeug.datastructures import MultiDict

from app.extensions import db
from app.models import FitnessGoal, Food, MealEntry, User, WeightEntry, Workout
from app.services.analytics_service import AnalyticsService
from app.services.burn_service import BurnService
from app.services.errors import ValidationError
from app.services.period_service import PeriodService
from app.services.report_service import ReportService

TODAY = date.today()


def add_workout(user, day, activity="Running", minutes=30):
    w = Workout(user_id=user.user_id, workout_date=day, activity_type=activity,
                duration_minutes=minutes)
    db.session.add(w)
    db.session.commit()
    return w


def add_weight(user, day, kg):
    db.session.add(WeightEntry(user_id=user.user_id, measurement_date=day, weight_kg=kg))
    db.session.commit()


def add_meal(user, day, kcal, qty=1):
    food = Food.query.filter_by(food_name=f"Test {kcal}").first()
    if food is None:
        food = Food(food_name=f"Test {kcal}", serving_description="1", calories_per_serving=kcal,
                    source="SYSTEM")
        db.session.add(food)
        db.session.commit()
    e = MealEntry(user_id=user.user_id, food_id=food.food_id, meal_date=day, meal_type="Lunch",
                  serving_quantity=qty)
    e.apply_snapshot(food)
    db.session.add(e)
    db.session.commit()


@pytest.fixture
def user(user_client):
    return User.query.one()


def test_fr17_burn_matches_hand_calculation(user):
    add_weight(user, TODAY - timedelta(days=10), 70)
    add_weight(user, TODAY - timedelta(days=2), 68)
    old = add_workout(user, TODAY - timedelta(days=5), "Running", 30)
    new = add_workout(user, TODAY, "Cycling", 90)
    result = BurnService.for_workouts(user, [old, new])
    assert dict(result["rows"])[old] == 343.0
    assert dict(result["rows"])[new] == 765.0
    assert result["kcal"] == 1108.0 and result["excluded"] == 0


def test_fr17_excluded_workouts_are_counted(user):
    first = add_workout(user, TODAY - timedelta(days=3))
    add_weight(user, TODAY - timedelta(days=1), 80)
    other = add_workout(user, TODAY, "Other", 40)
    yoga = add_workout(user, TODAY, "Yoga", 60)
    result = BurnService.for_workouts(user, [first, other, yoga])
    assert result["excluded"] == 2 and result["counted"] == 1 and result["kcal"] == 200.0


def test_fr15_new_account_shows_only_empty_states(user_client):
    r = user_client.get("/dashboard")
    assert r.status_code == 200
    for text in (b"Getting started", b"No workouts on this day", b"No meals logged on this day",
                 b"No weight recorded", b"No active goals", b"No workouts in this period"):
        assert text in r.data
    assert b"Not enough data" in r.data


def test_fr15_widgets_equal_records_of_the_day(user, user_client):
    add_weight(user, TODAY - timedelta(days=1), 60)
    add_workout(user, TODAY, "Walking", 40)
    add_workout(user, TODAY, "Running", 20)
    add_workout(user, TODAY - timedelta(days=1), "Running", 99)
    add_meal(user, TODAY, 500, 2)
    s = AnalyticsService.day_summary(user, TODAY)
    assert s["sessions"] == 2 and s["minutes"] == 60
    assert s["burn"]["kcal"] == 336.0
    assert s["nutrition"]["calories"] == 1000
    page = user_client.get("/dashboard").data
    assert b"60 minutes in total" in page and b"336" in page


def test_fr15_future_day_rejected(user_client):
    future = (TODAY + timedelta(days=1)).isoformat()
    assert user_client.get(f"/dashboard?day={future}").status_code == 400


def test_fr16_presets_and_invalid_ranges():
    wed = date(2026, 12, 16)
    week = PeriodService.preset("this_week", wed)
    assert (week.start, week.end) == (date(2026, 12, 14), date(2026, 12, 20))
    assert len(PeriodService.preset("last_7", wed).days) == 7
    assert PeriodService.preset("this_month", wed).end == date(2026, 12, 31)
    with pytest.raises(ValidationError):
        PeriodService.resolve(MultiDict({"period": "custom", "start": "2026-05-10",
                                         "end": "2026-05-01"}))
    with pytest.raises(ValidationError):
        PeriodService.resolve(MultiDict({"period": "custom", "start": "2025-01-01",
                                         "end": "2026-02-01"}))


def test_fr16_chart_values_equal_sums(user):
    start = TODAY - timedelta(days=6)
    add_workout(user, start, minutes=30)
    add_workout(user, start, minutes=15)
    add_workout(user, TODAY, minutes=50)
    add_meal(user, start, 1800)
    add_meal(user, TODAY, 2200)
    db.session.add(FitnessGoal(user_id=user.user_id, goal_type="CALORIES", title="c",
                               target_value=2000, unit="kcal", start_date=start))
    db.session.commit()
    c = AnalyticsService.charts(user, PeriodService.preset("last_7", TODAY))
    assert c["minutes"][0] == 45 and c["minutes"][-1] == 50 and sum(c["minutes"]) == 95
    assert c["calories"][0] == 1800 and c["calories"][1] is None
    assert c["avg_kcal"] == 2000 and c["logged_days"] == 2 and c["target"] == 2000
    assert c["sessions"] == 3 and c["total_minutes"] == 95


def test_fr16_empty_period_shows_empty_state(user_client):
    r = user_client.get("/dashboard?period=custom&start=2020-01-01&end=2020-01-31")
    assert b"No workouts in this period" in r.data and b"No meals in this period" in r.data


def test_fr24_report_figures_equal_records(user, user_client):
    start = TODAY - timedelta(days=9)
    add_weight(user, start, 80)
    add_weight(user, TODAY, 78)
    add_workout(user, start, "Running", 60)
    add_workout(user, TODAY, "Running", 30)
    add_workout(user, TODAY, "Other", 20)
    add_meal(user, TODAY, 1500)
    period = PeriodService.preset("last_30", TODAY)
    r = ReportService.build(user, period)
    running = next(a for a in r["activities"] if a["activity"] == "Running")
    assert running["sessions"] == 2 and running["minutes"] == 90
    assert running["kcal"] == 1166.2
    assert r["burn"]["excluded"] == 1 and r["sessions"] == 3 and r["minutes"] == 110
    assert r["weight"]["change"] == -2.0 and r["avg_kcal"] == 1500
    assert user_client.get("/reports/?period=last_30").status_code == 200


def test_fr24_empty_period_has_no_numbers(user, user_client):
    r = user_client.get("/reports/?period=custom&start=2020-01-01&end=2020-01-31")
    assert b"Nothing recorded in this period" in r.data and b'class="big"' not in r.data


def test_fr24_invalid_range_rejected(user_client):
    r = user_client.get("/reports/?period=custom&start=2026-05-10&end=2026-05-01")
    assert r.status_code == 400 and b"must not be after" in r.data


def test_fr24_only_own_records(two_users):
    a, b = two_users
    ua = User.query.filter_by(email="a@example.com").one()
    add_workout(ua, TODAY, "Running", 45)
    r = b.get("/reports/?period=last_7")
    assert b"Nothing recorded in this period" in r.data
