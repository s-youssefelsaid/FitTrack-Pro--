import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db

PASSWORD = "Secret123"


@pytest.fixture
def app():
    app = create_app(TestConfig)

    @app.before_request
    def _fresh_login_user():
        from flask import g
        g.pop("_login_user", None)

    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, email="mona@example.com", name="Mona Adel", password=PASSWORD, **extra):
    data = {"full_name": name, "email": email, "password": password,
            "confirm_password": password, **extra}
    return client.post("/register", data=data)


def login(client, email="mona@example.com", password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture
def user_client(client):
    register(client)
    login(client)
    return client


@pytest.fixture
def two_users(app):
    a, b = app.test_client(), app.test_client()
    register(a, "a@example.com", "User A")
    register(b, "b@example.com", "User B")
    login(a, "a@example.com")
    login(b, "b@example.com")
    return a, b
