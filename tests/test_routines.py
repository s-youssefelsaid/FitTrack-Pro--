from werkzeug.datastructures import MultiDict

from app.extensions import db
from app.models import FavoriteRoutine, RoutineShare, User, Workout, WorkoutRoutine


def routine_form(title="Leg day", category="Strength", exercises=(("Squat", 4, 8, 40),), **kw):
    data = MultiDict({"title": title, "category": category, "description": ""} | kw)
    for name, sets, reps, res in exercises:
        data.add("ex_name", name)
        data.add("ex_sets", str(sets))
        data.add("ex_reps", str(reps))
        data.add("ex_resistance", "" if res is None else str(res))
    return data


def create(client, **kw):
    return client.post("/routines/new", data=routine_form(**kw))


def rid(title="Leg day"):
    return WorkoutRoutine.query.filter_by(title=title).one().routine_id


def test_fr18_create_and_find_by_title_and_category(user_client):
    assert create(user_client).status_code == 302
    create(user_client, title="Morning run", category="Cardio", exercises=(("Run", 1, 1, None),))
    assert b"Leg day" in user_client.get("/routines/?q=leg").data
    page = user_client.get("/routines/?category=Cardio").data
    assert b"Morning run" in page and b"Leg day" not in page


def test_fr18_validation(user_client):
    assert create(user_client, title="ab").status_code == 400
    assert create(user_client, exercises=()).status_code == 400
    assert create(user_client, exercises=(("Squat", 0, 8, 40),)).status_code == 400
    many = tuple((f"Ex {i}", 3, 10, None) for i in range(31))
    assert create(user_client, exercises=many).status_code == 400
    create(user_client)
    r = create(user_client, title="LEG DAY")
    assert r.status_code == 400 and b"already have a routine" in r.data
    assert WorkoutRoutine.query.count() == 1


def test_fr18_edit_keeps_order_and_owner_only(two_users):
    a, b = two_users
    create(a)
    r = rid()
    a.post(f"/routines/{r}/edit", data=routine_form(exercises=(("Bench", 3, 8, 50), ("Row", 3, 10, 40))))
    names = [e.exercise_name for e in WorkoutRoutine.query.one().exercises]
    assert names == ["Bench", "Row"]
    assert b.get(f"/routines/{r}").status_code == 404
    assert b.post(f"/routines/{r}/delete").status_code == 404


def test_fr18_delete_removes_shares_and_favorites(two_users):
    a, b = two_users
    create(a)
    r = rid()
    a.post(f"/routines/{r}/share", data={"email": "b@example.com"})
    b.post(f"/routines/{r}/favorite")
    assert RoutineShare.query.count() == 1 and FavoriteRoutine.query.count() == 1
    a.post(f"/routines/{r}/delete")
    assert WorkoutRoutine.query.count() == 0
    assert RoutineShare.query.count() == 0 and FavoriteRoutine.query.count() == 0


def test_fr19_favorite_toggles_and_persists(user_client):
    create(user_client)
    r = rid()
    user_client.post(f"/routines/{r}/favorite")
    assert FavoriteRoutine.query.count() == 1
    assert "★".encode() in user_client.get("/routines/").data
    user_client.post(f"/routines/{r}/favorite")
    assert FavoriteRoutine.query.count() == 0


def test_fr19_cannot_favorite_invisible_routine(two_users):
    a, b = two_users
    create(a)
    b.post(f"/routines/{rid()}/favorite")
    assert FavoriteRoutine.query.count() == 0


def test_fr20_share_visible_to_recipient_only(app, two_users):
    a, b = two_users
    from .conftest import login, register
    c = app.test_client()
    register(c, "c@example.com", "User C")
    login(c, "c@example.com")
    create(a)
    r = rid()
    assert a.post(f"/routines/{r}/share", data={"email": "B@example.com"}).status_code == 302
    assert b"Leg day" in b.get("/routines/shared").data
    assert b.get(f"/routines/{r}").status_code == 200
    assert c.get(f"/routines/{r}").status_code == 404
    assert b.post(f"/routines/{r}/edit", data=routine_form(title="Hacked")).status_code == 404


def test_fr20_share_errors(two_users):
    a, _ = two_users
    create(a)
    r = rid()
    assert b"no registered user" in a.post(f"/routines/{r}/share", data={"email": "x@example.com"}).data
    assert b"with yourself" in a.post(f"/routines/{r}/share", data={"email": "a@example.com"}).data
    a.post(f"/routines/{r}/share", data={"email": "b@example.com"})
    assert a.post(f"/routines/{r}/share", data={"email": "b@example.com"}).status_code == 409


def test_fr20_revoke_hides_routine_and_removes_favorite(two_users):
    a, b = two_users
    create(a)
    r = rid()
    a.post(f"/routines/{r}/share", data={"email": "b@example.com"})
    b.post(f"/routines/{r}/favorite")
    share = RoutineShare.query.one()
    a.post(f"/routines/{r}/share/{share.share_id}/revoke")
    assert b.get(f"/routines/{r}").status_code == 404
    assert b"Leg day" not in b.get("/routines/shared").data
    assert FavoriteRoutine.query.count() == 0
    a.post(f"/routines/{r}/share/{share.share_id}/revoke")
    assert RoutineShare.query.one().revoked_at is not None


def test_fr21_copy_is_independent_and_numbered(two_users):
    a, b = two_users
    create(a)
    r = rid()
    a.post(f"/routines/{r}/share", data={"email": "b@example.com"})
    b.post(f"/routines/{r}/copy")
    b.post(f"/routines/{r}/copy")
    ub = User.query.filter_by(email="b@example.com").one()
    titles = sorted(x.title for x in WorkoutRoutine.query.filter_by(owner_user_id=ub.user_id))
    assert titles == ["Leg day (copy 2)", "Leg day (copy)"]
    copy = WorkoutRoutine.query.filter_by(title="Leg day (copy)").one()
    b.post(f"/routines/{copy.routine_id}/edit", data=routine_form(title="Mine now"))
    assert db.session.get(WorkoutRoutine, r).title == "Leg day"
    share = RoutineShare.query.one()
    a.post(f"/routines/{r}/share/{share.share_id}/revoke")
    assert WorkoutRoutine.query.filter_by(title="Mine now").count() == 1
    assert b"no longer available" in b.post(f"/routines/{r}/copy", follow_redirects=True).data


def test_log_workout_from_routine_records_link(user_client):
    create(user_client)
    r = rid()
    page = user_client.get(f"/workouts/new?routine={r}").data
    assert b'name="routine_id"' in page and b"Squat" in page
    data = MultiDict({"workout_date": "2026-12-01", "activity_type": "Strength Training",
                      "duration_minutes": "40", "routine_id": str(r)})
    user_client.post("/workouts/new", data=data)
    assert Workout.query.one().routine_id == r
