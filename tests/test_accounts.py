from datetime import datetime, timedelta

from app.models import User
from app.services.auth_service import AuthService
from app.services.errors import AuthError

from .conftest import PASSWORD, login, register


def test_fr01_valid_registration_creates_one_hashed_account(client):
    r = register(client)
    assert r.status_code == 302
    users = User.query.all()
    assert len(users) == 1
    assert users[0].password_hash != PASSWORD and users[0].password_hash.startswith("$2")


def test_fr01_duplicate_email_case_insensitive(client):
    register(client)
    r = register(client, email="MONA@Example.com")
    assert r.status_code == 400 and b"already registered" in r.data
    assert User.query.count() == 1


def test_fr01_each_rule_has_own_message(client):
    r = client.post("/register", data={"full_name": "M", "email": "bad", "password": "short",
                                       "confirm_password": "x", "height_cm": "20"})
    assert r.status_code == 400
    for msg in (b"at least 2", b"valid email", b"at least 8", b"between 50 and 250"):
        assert msg in r.data
    assert User.query.count() == 0


def test_fr01_password_mismatch(client):
    r = client.post("/register", data={"full_name": "Mona", "email": "m@x.com",
                                       "password": "Secret123", "confirm_password": "Secret124"})
    assert b"do not match" in r.data and User.query.count() == 0


def test_fr02_login_logout_and_protected_pages(client):
    register(client)
    assert client.get("/dashboard").status_code == 302
    r = login(client)
    assert r.status_code == 302 and "/dashboard" in r.location
    assert client.get("/dashboard").status_code == 200
    client.post("/logout")
    for url in ("/dashboard", "/goals/", "/weight/", "/profile/"):
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.location


def test_fr02_generic_message(client):
    register(client)
    r1 = login(client, password="Wrong1234")
    r2 = login(client, email="nobody@example.com")
    assert b"Incorrect email or password" in r1.data and b"Incorrect email or password" in r2.data


def test_fr02_lockout_after_five_failures(app, client):
    register(client)
    now = datetime(2026, 1, 1, 10, 0)
    for _ in range(5):
        try:
            AuthService.authenticate("mona@example.com", "Wrong1234", now=now)
        except AuthError:
            pass
    try:
        AuthService.authenticate("mona@example.com", PASSWORD, now=now + timedelta(minutes=5))
        assert False, "should be locked"
    except AuthError as e:
        assert "locked" in e.message
    assert AuthService.authenticate("mona@example.com", PASSWORD, now=now + timedelta(minutes=16))


def test_fr02_no_store_header(user_client):
    assert user_client.get("/dashboard").headers["Cache-Control"] == "no-store"


def test_fr03_edit_profile(user_client):
    r = user_client.post("/profile/", data={"full_name": "Mona A.", "email": "mona@example.com",
                                            "height_cm": "166.5",
                                            "preferred_routine_category": "Cardio"})
    assert r.status_code == 302
    page = user_client.get("/profile/").data
    assert b"Mona A." in page and b"166.5" in page


def test_fr03_email_change_needs_current_password(user_client):
    r = user_client.post("/profile/", data={"full_name": "Mona", "email": "new@example.com"})
    assert r.status_code == 400 and b"current password" in r.data
    r = user_client.post("/profile/", data={"full_name": "Mona", "email": "new@example.com",
                                            "current_password": PASSWORD})
    assert r.status_code == 302
    assert User.query.first().email == "new@example.com"


def test_fr03_change_password(user_client, client):
    r = user_client.post("/profile/password", data={"current_password": "nope",
                                                    "new_password": "Another123",
                                                    "confirm_new_password": "Another123"})
    assert r.status_code == 400
    r = user_client.post("/profile/password", data={"current_password": PASSWORD,
                                                    "new_password": "Another123",
                                                    "confirm_new_password": "Another123"})
    assert r.status_code == 302
    assert User.query.first().verify_password("Another123")
