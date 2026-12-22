from datetime import date, datetime, time, timedelta

import pytest
from werkzeug.datastructures import MultiDict

from app.extensions import db
from app.models import (FavoriteRoutine, FitnessGoal, Food, MealEntry, Reminder, RoutineExercise,
                        SmartRecommendation, User, Workout, WorkoutRoutine)
from app.services.coach_service import (CategoryMatchRule, CoachService, FrequencyDeclineRule,
                                        GoalReviewRule, RoutineForGoalRule)
from app.services.reminder_service import ReminderService

TODAY = date(2026, 12, 16)


@pytest.fixture
def user(user_client):
    return User.query.one()


def workouts(user, days_ago_list):
    for d in days_ago_list:
        db.session.add(Workout(user_id=user.user_id, workout_date=TODAY - timedelta(days=d),
                               activity_type="Running", duration_minutes=30))
    db.session.commit()


def goal(user, gtype, target, start):
    db.session.add(FitnessGoal(user_id=user.user_id, goal_type=gtype, title=gtype,
                               target_value=target, unit="x", start_date=start))
    db.session.commit()


def routine(user, title, category):
    r = WorkoutRoutine(owner_user_id=user.user_id, title=title, category=category,
                       exercises=[RoutineExercise(sequence_number=1, exercise_name="Squat",
                                                  target_sets=3, target_repetitions=10)])
    db.session.add(r)
    db.session.commit()
    return r


def test_sr01_fires_only_below_target_with_a_routine(user):
    goal(user, "FREQUENCY", 3, TODAY - timedelta(days=30))
    assert RoutineForGoalRule().evaluate(user, TODAY) is None
    user.preferred_routine_category = "Cardio"
    routine(user, "Strength A", "Strength")
    pick = routine(user, "Run club", "Cardio")
    s = RoutineForGoalRule().evaluate(user, TODAY)
    assert s.rule_id == "SR-01" and s.routine_id == pick.routine_id and "Run club" in s.message
    workouts(user, [0, 1, 2])
    assert RoutineForGoalRule().evaluate(user, TODAY) is None


def test_sr02_frequency_decline(user):
    workouts(user, [8, 9, 10, 11, 1])
    s = FrequencyDeclineRule().evaluate(user, TODAY)
    assert s and "1 workout(s)" in s.message and "from 4" in s.message
    workouts(user, [2, 3])
    assert FrequencyDeclineRule().evaluate(user, TODAY) is None


def test_sr02_skipped_with_little_history(user):
    workouts(user, [8, 9])
    assert FrequencyDeclineRule().evaluate(user, TODAY) is None


def test_sr03_calorie_goal_review(user):
    goal(user, "CALORIES", 2000, TODAY - timedelta(days=30))
    food = Food(food_name="F", serving_description="1", calories_per_serving=1000, source="SYSTEM")
    db.session.add(food)
    db.session.commit()
    for d in range(3):
        e = MealEntry(user_id=user.user_id, food_id=food.food_id, meal_type="Lunch",
                      meal_date=TODAY - timedelta(days=d), serving_quantity=1.5)
        e.apply_snapshot(food)
        db.session.add(e)
    db.session.commit()
    assert GoalReviewRule().evaluate(user, TODAY) is None
    e = MealEntry(user_id=user.user_id, food_id=food.food_id, meal_type="Lunch",
                  meal_date=TODAY - timedelta(days=3), serving_quantity=1.5)
    e.apply_snapshot(food)
    db.session.add(e)
    db.session.commit()
    s = GoalReviewRule().evaluate(user, TODAY)
    assert s and "1500" in s.message


def test_sr03_frequency_goal_review(user):
    goal(user, "FREQUENCY", 4, TODAY - timedelta(days=20))
    workouts(user, [1, 5])
    s = GoalReviewRule().evaluate(user, TODAY)
    assert s and "1 sessions a week" in s.message


def test_sr04_category_match_excludes_favorites(user):
    assert CategoryMatchRule().evaluate(user, TODAY) is None
    user.preferred_routine_category = "HIIT"
    r = routine(user, "Tabata", "HIIT")
    assert CategoryMatchRule().evaluate(user, TODAY).routine_id == r.routine_id
    db.session.add(FavoriteRoutine(user_id=user.user_id, routine_id=r.routine_id))
    db.session.commit()
    assert CategoryMatchRule().evaluate(user, TODAY) is None


def test_fr22_explanations_limit_and_dismissal(user, user_client):
    user.preferred_routine_category = "HIIT"
    goal(user, "FREQUENCY", 5, TODAY - timedelta(days=30))
    routine(user, "Tabata", "HIIT")
    workouts(user, [8, 9, 10, 11])
    recs = CoachService.suggestions(user, TODAY)
    assert 1 <= len(recs) <= 3 and all(r.explanation for r in recs)
    page = user_client.get("/dashboard").data
    assert b"Why am I seeing this?" in page and b"not medical advice" in page
    first = recs[0]
    user_client.post(f"/coach/{first.recommendation_id}/dismiss")
    again = CoachService.suggestions(user, TODAY)
    assert first.rule_id not in [r.rule_id for r in again]
    assert SmartRecommendation.query.filter_by(status="DISMISSED").count() == 1


def test_fr22_no_suggestions_message(user_client):
    assert b"No suggestions right now" in user_client.get("/dashboard").data


def reminder_form(**kw):
    data = MultiDict({"reminder_type": "WORKOUT", "reminder_time": "18:00", "label": ""} | kw)
    for d in kw.pop("days", ["0", "2"]):
        data.add("days", d)
    return data


def test_fr23_create_validate_and_limit(user_client):
    assert user_client.post("/reminders/", data=reminder_form()).status_code == 302
    bad = MultiDict({"reminder_type": "WORKOUT", "reminder_time": "18:00"})
    assert b"at least one day" in user_client.post("/reminders/", data=bad).data
    assert user_client.post("/reminders/", data=reminder_form(reminder_time="25:00")).status_code == 400
    for _ in range(9):
        user_client.post("/reminders/", data=reminder_form())
    assert Reminder.query.count() == 10
    assert user_client.post("/reminders/", data=reminder_form()).status_code == 409


def test_fr23_due_only_when_active_and_in_window(user):
    wed_1810 = datetime(2026, 12, 16, 18, 10)
    db.session.add_all([
        Reminder(user_id=user.user_id, reminder_type="WORKOUT", reminder_time=time(18, 0),
                 days_of_week="2", is_active=True),
        Reminder(user_id=user.user_id, reminder_type="MEAL", reminder_time=time(18, 5),
                 days_of_week="2", is_active=False),
        Reminder(user_id=user.user_id, reminder_type="MEAL", reminder_time=time(18, 0),
                 days_of_week="3", is_active=True),
        Reminder(user_id=user.user_id, reminder_type="MEAL", reminder_time=time(19, 0),
                 days_of_week="2", is_active=True)])
    db.session.commit()
    due = ReminderService.due(user, wed_1810)
    assert [(r.reminder_type, r.reminder_time) for r in due] == [("WORKOUT", time(18, 0))]
    assert ReminderService.due(user, datetime(2026, 12, 16, 19, 30))[0].reminder_time == time(19, 0)


def test_fr23_owner_only(two_users):
    a, b = two_users
    a.post("/reminders/", data=reminder_form())
    rid = Reminder.query.one().reminder_id
    assert b.get(f"/reminders/{rid}/edit").status_code == 404
    assert b.post(f"/reminders/{rid}/delete").status_code == 404
    a.post(f"/reminders/{rid}/status", data={"active": "0"})
    assert Reminder.query.one().is_active is False
