import ast
import importlib
import inspect
import pathlib
from datetime import date

import pytest

from app.controllers import DOMAINS
from app.extensions import db
from app.models import User, WeightEntry
from app.repositories.base import BaseRepository, DuplicateRecordError
from app.repositories.weight_repository import WeightRepository


def test_blueprints_are_grouped_by_domain_package(app):
    expected = {"auth", "profile", "dashboard", "reports", "goals", "coach", "workouts", "history",
                "meals", "foods", "weight", "routines", "reminders", "water", "account", "records"}
    assert set(app.blueprints) == expected
    for name, bp in app.blueprints.items():
        package = bp.import_name.split(".")
        assert package[:2] == ["app", "controllers"] and package[2] in DOMAINS, name


APP = pathlib.Path(__file__).resolve().parents[1] / "src" / "app"


def _imports(path):
    tree = ast.parse(path.read_text())
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            found.add(("." * node.level) + (node.module or ""))
        elif isinstance(node, ast.Import):
            found.update(a.name for a in node.names)
    return found


def _modules(folder):
    return [p for p in (APP / folder).rglob("*.py")]


def test_controllers_never_touch_storage():
    for path in _modules("controllers"):
        for name in _imports(path):
            stripped = name.lstrip(".")
            assert not stripped.startswith(("models", "extensions", "repositories", "sqlalchemy")), \
                f"{path.name} imports {name}"


def test_services_have_no_http_or_sql():
    for path in _modules("services"):
        for name in _imports(path):
            stripped = name.lstrip(".")
            assert not stripped.startswith(("flask", "sqlalchemy", "extensions")), \
                f"{path.name} imports {name}"


def test_every_repository_extends_base():
    for path in _modules("repositories"):
        if path.stem in ("__init__", "base"):
            continue
        module = importlib.import_module(f"app.repositories.{path.stem}")
        classes = [c for _, c in inspect.getmembers(module, inspect.isclass)
                   if c.__module__ == module.__name__ and c.__name__.endswith("Repository")]
        assert classes and all(issubclass(c, BaseRepository) for c in classes), path.name


def test_base_repository_owner_filter_count_and_duplicates(user_client):
    user = User.query.one()
    entry = WeightRepository.add(WeightEntry(user_id=user.user_id, measurement_date=date(2026, 12, 1),
                                             weight_kg=70))
    assert WeightRepository.get_owned(entry.weight_id, user.user_id) is entry
    assert WeightRepository.get_owned(entry.weight_id, user.user_id + 1) is None
    assert WeightRepository.count_for_user(user.user_id) == 1
    with pytest.raises(DuplicateRecordError):
        WeightRepository.add(WeightEntry(user_id=user.user_id, measurement_date=date(2026, 12, 1),
                                         weight_kg=71))
    assert WeightRepository.count_for_user(user.user_id) == 1
    assert db.session.is_active
