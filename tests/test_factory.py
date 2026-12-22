import pytest

from app import create_app, resolve_config
from app.config import DevelopmentConfig, ProductionConfig, TestingConfig
from app.extensions import db
from app.models import Food, User

from .conftest import register


def test_config_names_resolve_to_classes():
    assert resolve_config("development") is DevelopmentConfig
    assert resolve_config("testing") is TestingConfig
    assert resolve_config("production") is ProductionConfig
    with pytest.raises(ValueError):
        resolve_config("staging")


def test_testing_apps_have_isolated_databases():
    first, second = create_app("testing"), create_app("testing")
    assert first is not second
    with first.app_context():
        assert first.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"
        register(first.test_client())
        assert User.query.count() == 1
        db.session.remove()
    with second.app_context():
        assert User.query.count() == 0
        db.session.remove()


def test_production_requires_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app("production")


def test_flask_config_environment_variable(monkeypatch):
    monkeypatch.setenv("FLASK_CONFIG", "testing")
    assert create_app().config["CONFIG_NAME"] == "TestConfig"


def test_seed_cli_command_runs_inside_the_factory_app():
    app = create_app("testing")
    runner = app.test_cli_runner()
    result = runner.invoke(args=["seed"])
    assert result.exit_code == 0 and "Seed complete" in result.output
    with app.app_context():
        assert Food.query.filter_by(source="SYSTEM").count() == 30
        assert User.query.filter_by(email="mona@example.com").count() == 1
        db.session.remove()
