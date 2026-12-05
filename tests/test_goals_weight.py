from datetime import date, timedelta

from app.extensions import db
from app.models import FitnessGoal, WeightEntry

TODAY = date.today().isoformat()


def goal(client, **kw):
    data = {"goal_type": "FREQUENCY", "title": "Train 4x", "target_value": "4",
            "start_date": TODAY} | kw
    return client.post("/goals/new", data=data)


def test_fr04_create_goal(user_client):
    assert goal(user_client).status_code == 302
    g = FitnessGoal.query.one()
    assert g.status == "ACTIVE" and g.unit == "sessions"
    assert b"Train 4x" in user_client.get("/goals/").data


def test_fr04_limits_and_dates(user_client):
    assert goal(user_client, target_value="30").status_code == 400
    assert goal(user_client, goal_type="CALORIES", target_value="200").status_code == 400
    assert goal(user_client, end_date=(date.today() - timedelta(days=1)).isoformat()).status_code == 400
    assert goal(user_client, target_value="abc").status_code == 400
    assert FitnessGoal.query.count() == 0


def test_fr04_one_active_goal_per_type(user_client):
    goal(user_client)
    r = goal(user_client, title="Another")
    assert r.status_code == 400 and b"already have an active" in r.data
    assert FitnessGoal.query.count() == 1


def test_fr05_edit_deactivate_reactivate(user_client):
    goal(user_client)
    gid = FitnessGoal.query.one().goal_id
    user_client.post(f"/goals/{gid}/edit", data={"title": "Train 5x", "target_value": "5",
                                                 "start_date": TODAY})
    assert FitnessGoal.query.one().title == "Train 5x"
    user_client.post(f"/goals/{gid}/status", data={"active": "0"})
    assert FitnessGoal.query.one().status == "INACTIVE"
    goal(user_client, title="New one")
    user_client.post(f"/goals/{gid}/status", data={"active": "1"})
    assert db.session.get(FitnessGoal, gid).status == "INACTIVE"


def test_fr05_other_users_goal_is_not_found(two_users):
    a, b = two_users
    goal(a)
    gid = FitnessGoal.query.one().goal_id
    assert b.get(f"/goals/{gid}/edit").status_code == 404
    assert b.post(f"/goals/{gid}/status", data={"active": "0"}).status_code == 404
    assert b"Train 4x" not in b.get("/goals/").data


def test_fr14_record_and_replace_same_date(user_client):
    r = user_client.post("/weight/", data={"measurement_date": TODAY, "weight_kg": "70.5"})
    assert r.status_code == 302
    r = user_client.post("/weight/", data={"measurement_date": TODAY, "weight_kg": "70.1"})
    assert r.status_code == 409 and b"Replace" in r.data
    user_client.post("/weight/", data={"measurement_date": TODAY, "weight_kg": "70.1",
                                       "replace": "1"})
    entries = WeightEntry.query.all()
    assert len(entries) == 1 and float(entries[0].weight_kg) == 70.1


def test_fr14_validation(user_client):
    future = (date.today() + timedelta(days=1)).isoformat()
    assert user_client.post("/weight/", data={"measurement_date": future,
                                              "weight_kg": "70"}).status_code == 400
    assert user_client.post("/weight/", data={"measurement_date": TODAY,
                                              "weight_kg": "500"}).status_code == 400
    assert user_client.post("/weight/", data={"measurement_date": TODAY,
                                              "weight_kg": "70.25"}).status_code == 400
    assert WeightEntry.query.count() == 0


def test_fr14_chart_in_date_order(user_client):
    from app.models import User
    from app.services.weight_service import WeightService
    for d, kg in ((3, 71), (10, 72), (1, 70)):
        user_client.post("/weight/", data={"measurement_date": (date.today() - timedelta(days=d)).isoformat(),
                                           "weight_kg": str(kg)})
    _, chart = WeightService.history(User.query.one())
    assert [p["y"] for p in chart] == [72, 71, 70]


def test_fr14_edit_delete_owner_only(two_users):
    a, b = two_users
    a.post("/weight/", data={"measurement_date": TODAY, "weight_kg": "80"})
    wid = WeightEntry.query.one().weight_id
    assert b.post(f"/weight/{wid}/delete").status_code == 404
    assert a.post(f"/weight/{wid}/edit", data={"measurement_date": TODAY,
                                               "weight_kg": "79.5"}).status_code == 302
    assert float(WeightEntry.query.one().weight_kg) == 79.5
    a.post(f"/weight/{wid}/delete")
    assert WeightEntry.query.count() == 0
