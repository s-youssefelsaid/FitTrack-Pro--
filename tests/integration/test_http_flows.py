import csv
import io
from datetime import date

import pytest
from werkzeug.datastructures import MultiDict

from app.models import Food, Reminder, RoutineShare, User, WorkoutRoutine

from ..conftest import PASSWORD, login, register

TODAY = date.today().isoformat()

PAGES = ["/dashboard", "/dashboard?period=last_30", "/goals/", "/goals/new", "/workouts/new", "/history/",
         "/history/?tab=meals", "/nutrition/", "/foods/", "/weight/", "/water/", "/routines/",
         "/routines/new", "/routines/shared", "/reminders/", "/reports/", "/records/", "/profile/",
         "/account/export", "/account/delete"]


@pytest.mark.parametrize("url", PAGES)
def test_every_page_renders_for_a_logged_in_user(user_client, url):
    assert user_client.get(url).status_code == 200


@pytest.mark.parametrize("url", PAGES)
def test_every_page_redirects_anonymous_users(client, url):
    r = client.get(url)
    assert r.status_code == 302 and "/login" in r.location


def test_public_pages_and_unknown_url(client):
    assert client.get("/").status_code == 302
    assert client.get("/login").status_code == 200 and client.get("/register").status_code == 200
    assert client.get("/no-such-page").status_code == 404


def test_member_journey_end_to_end(client):
    assert register(client, "sara@example.com", "Sara Nabil").status_code == 302
    assert login(client, "sara@example.com").status_code == 302
    client.post("/profile/", data={"full_name": "Sara N.", "email": "sara@example.com", "height_cm": "168",
                                   "preferred_routine_category": "Cardio"})
    client.post("/goals/new", data={"goal_type": "FREQUENCY", "title": "3 a week", "target_value": "3",
                                    "start_date": TODAY})
    client.post("/goals/new", data={"goal_type": "CALORIES", "title": "2000 kcal", "target_value": "2000",
                                    "start_date": TODAY})
    client.post("/weight/", data={"measurement_date": TODAY, "weight_kg": "64"})
    client.post("/workouts/new", data=MultiDict([
        ("workout_date", TODAY), ("activity_type", "Strength Training"), ("duration_minutes", "60"),
        ("notes", "gym"), ("ex_name", "Squat"), ("ex_sets", "4"), ("ex_reps", "8"), ("ex_resistance", "40"),
        ("ex_notes", "")]))
    client.post("/workouts/new", data={"workout_date": TODAY, "activity_type": "Running",
                                       "duration_minutes": "30"})
    client.post("/foods/", data={"food_name": "Oat bowl", "serving_description": "1 bowl",
                                 "calories_per_serving": "400", "protein_g": "15"})
    food = Food.query.filter_by(food_name="Oat bowl").one()
    client.post("/nutrition/", data={"meal_date": TODAY, "meal_type": "Breakfast",
                                     "food_id": str(food.food_id), "serving_quantity": "2"})
    client.post("/water/", data={"entry_date": TODAY, "amount_ml": "750"})

    dash = client.get("/dashboard").data
    assert b"90 minutes in total" in dash and b"800" in dash and b"Streak: 1 day(s)" in dash
    assert b"3 a week" in dash and b"2 of 3 sessions this week" in dash
    history = client.get("/history/?q=gym").data
    assert b"1 sessions" in history
    report = client.get("/reports/?period=last_7").data
    assert b"Strength Training" in report and b"Running" in report
    assert b"Squat" in client.get("/records/").data
    rows = list(csv.reader(io.StringIO(client.get("/account/export/meals.csv").data.decode())))
    assert rows[1][2] == "Oat bowl" and rows[1][4] == "800"

    client.post("/logout")
    assert "/login" in client.get("/dashboard").location


def test_routine_sharing_journey_between_two_members(app):
    owner, friend = app.test_client(), app.test_client()
    register(owner, "owner@example.com", "Owner")
    register(friend, "friend@example.com", "Friend")
    login(owner, "owner@example.com")
    login(friend, "friend@example.com")
    owner.post("/routines/new", data=MultiDict([("title", "Push day"), ("category", "Strength"),
                                                ("ex_name", "Bench"), ("ex_sets", "4"), ("ex_reps", "6"),
                                                ("ex_resistance", "60")]))
    rid = WorkoutRoutine.query.one().routine_id
    assert friend.get(f"/routines/{rid}").status_code == 404
    owner.post(f"/routines/{rid}/share", data={"email": "friend@example.com"})
    assert b"Push day" in friend.get("/routines/shared").data
    friend.post(f"/routines/{rid}/favorite")
    friend.post(f"/routines/{rid}/copy")
    assert WorkoutRoutine.query.filter_by(title="Push day (copy)").count() == 1
    page = friend.get(f"/workouts/new?routine={rid}").data
    assert b"Bench" in page
    share = RoutineShare.query.one()
    owner.post(f"/routines/{rid}/share/{share.share_id}/revoke")
    assert friend.get(f"/routines/{rid}").status_code == 404
    assert b"Push day (copy)" in friend.get("/routines/").data


def test_reminder_and_coach_journey(user_client):
    days = [("days", str(d)) for d in range(7)]
    user_client.post("/reminders/", data=MultiDict([("reminder_type", "MEAL"), ("reminder_time", "00:00"),
                                                    ("label", "Log meals")] + days))
    rid = Reminder.query.one().reminder_id
    user_client.post(f"/reminders/{rid}/edit", data=MultiDict([("reminder_type", "WORKOUT"),
                                                               ("reminder_time", "07:30"), ("days", "1")]))
    assert Reminder.query.one().reminder_type == "WORKOUT"
    user_client.post(f"/reminders/{rid}/status", data={"active": "0"})
    user_client.post(f"/reminders/{rid}/delete")
    assert Reminder.query.count() == 0
    user_client.post("/profile/", data={"full_name": "Mona", "email": "mona@example.com",
                                        "preferred_routine_category": "HIIT"})
    user_client.post("/routines/new", data=MultiDict([("title", "Tabata"), ("category", "HIIT"),
                                                      ("ex_name", "Burpee"), ("ex_sets", "8"),
                                                      ("ex_reps", "10"), ("ex_resistance", "")]))
    dash = user_client.get("/dashboard").data
    assert b"SR-04" in dash and b"Tabata" in dash


def test_account_deletion_journey(client):
    register(client)
    login(client)
    client.post("/weight/", data={"measurement_date": TODAY, "weight_kg": "70"})
    r = client.post("/account/delete", data={"password": PASSWORD, "confirm": "DELETE"},
                    follow_redirects=True)
    assert b"were deleted" in r.data and User.query.count() == 0
