from datetime import date, timedelta

from werkzeug.datastructures import MultiDict

from app.models import ExerciseEntry, Workout

TODAY = date.today().isoformat()


def log(client, exercises=(), **kw):
    data = MultiDict({"workout_date": TODAY, "activity_type": "Running",
                      "duration_minutes": "30", "notes": ""} | kw)
    for name, sets, reps, res in exercises:
        data.add("ex_name", name)
        data.add("ex_sets", str(sets))
        data.add("ex_reps", str(reps))
        data.add("ex_resistance", "" if res is None else str(res))
        data.add("ex_notes", "")
    return client.post("/workouts/new", data=data)


def test_fr07_log_workout(user_client):
    assert log(user_client).status_code == 302
    assert Workout.query.count() == 1
    assert b"Running" in user_client.get("/history/").data


def test_fr07_validation(user_client):
    future = (date.today() + timedelta(days=1)).isoformat()
    assert log(user_client, workout_date=future).status_code == 400
    assert log(user_client, duration_minutes="0").status_code == 400
    assert log(user_client, duration_minutes="601").status_code == 400
    assert log(user_client, activity_type="Dancing").status_code == 400
    assert log(user_client, notes="x" * 501).status_code == 400
    assert Workout.query.count() == 0


def test_fr08_exercises_saved_in_order_with_volume(user_client):
    log(user_client, activity_type="Strength Training",
        exercises=[("Squat", 4, 8, 40), ("Push-up", 3, 15, None), ("Deadlift", 3, 5, 92.5)])
    w = Workout.query.one()
    assert [e.exercise_name for e in w.exercises] == ["Squat", "Push-up", "Deadlift"]
    assert w.exercises[0].volume == 1280
    assert w.exercises[1].volume is None
    assert w.exercises[2].volume == 1387.5


def test_fr08_invalid_exercise_rejects_whole_workout(user_client):
    r = log(user_client, exercises=[("Squat", 0, 8, 40)])
    assert r.status_code == 400 and b"Exercise 1" in r.data
    assert Workout.query.count() == 0 and ExerciseEntry.query.count() == 0


def test_fr09_edit_and_delete(user_client):
    log(user_client, exercises=[("Squat", 4, 8, 40)], duration_minutes="450")
    wid = Workout.query.one().workout_id
    data = MultiDict({"workout_date": TODAY, "activity_type": "Running", "duration_minutes": "45"})
    assert user_client.post(f"/workouts/{wid}/edit", data=data).status_code == 302
    w = Workout.query.one()
    assert w.duration_minutes == 45 and w.exercises == []
    user_client.post(f"/workouts/{wid}/delete")
    assert Workout.query.count() == 0 and ExerciseEntry.query.count() == 0


def test_fr09_other_user_cannot_touch(two_users):
    a, b = two_users
    log(a)
    wid = Workout.query.one().workout_id
    assert b.get(f"/workouts/{wid}").status_code == 404
    assert b.post(f"/workouts/{wid}/delete").status_code == 404
    assert Workout.query.count() == 1


def test_fr10_filters_and_paging(user_client):
    base = date.today() - timedelta(days=40)
    for i in range(12):
        log(user_client, workout_date=(base + timedelta(days=i)).isoformat(),
            activity_type="Running" if i % 2 == 0 else "Yoga", duration_minutes=str(10 + i),
            notes="park run" if i == 4 else "")
    r = user_client.get("/history/?tab=workouts")
    assert b"12 sessions" in r.data and b"Page 1 of 2" in r.data
    r = user_client.get("/history/?tab=workouts&activity=Running")
    assert b"6 sessions" in r.data and b"Yoga</td>" not in r.data
    r = user_client.get(f"/history/?activity=Running&start={(base + timedelta(days=2)).isoformat()}"
                        f"&end={(base + timedelta(days=6)).isoformat()}")
    assert b"3 sessions" in r.data and b"42 minutes" in r.data
    r = user_client.get("/history/?q=park")
    assert b"1 sessions" in r.data
    r = user_client.get("/history/?activity=Cycling")
    assert b"No records match your filters" in r.data


def test_fr10_keyword_matches_exercise_name(user_client):
    log(user_client, activity_type="Strength Training", exercises=[("Bench press", 3, 8, 60)])
    log(user_client)
    assert b"1 sessions" in user_client.get("/history/?q=bench").data


def test_fr10_invalid_range(user_client):
    r = user_client.get("/history/?start=2026-05-10&end=2026-05-01")
    assert r.status_code == 400 and b"must not be after" in r.data


def test_fr10_empty_state(user_client):
    assert b"No workouts logged yet" in user_client.get("/history/").data
