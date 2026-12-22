import threading

import pytest

from app.core.hashing import (HASHERS, BcryptAdapter, PasswordHasher, WerkzeugPbkdf2Adapter,
                              current_hasher, verify_any)
from app.core.settings import RuleSettings, settings
from app.models import User, Workout
from app.services.burn_service import BurnService
from app.services.coach_service import RULES, SmartRule


@pytest.fixture(autouse=True)
def fresh_settings():
    RuleSettings.reset()
    yield
    RuleSettings.reset()


def test_singleton_returns_one_shared_instance():
    assert settings() is settings() is RuleSettings()
    seen = []
    threads = [threading.Thread(target=lambda: seen.append(RuleSettings())) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert all(s is seen[0] for s in seen)


def test_singleton_loads_overrides_once_and_burn_uses_it(monkeypatch):
    monkeypatch.setenv("FITTRACK_MET_OVERRIDES", '{"Yoga": 3.0}')
    assert settings().met_for("Yoga") == 3.0
    monkeypatch.setenv("FITTRACK_MET_OVERRIDES", '{"Yoga": 9.0}')
    assert settings().met_for("Yoga") == 3.0
    w = Workout(activity_type="Yoga", duration_minutes=60)
    assert BurnService.estimate(w, 70) == 210.0


@pytest.mark.parametrize("adapter", [BcryptAdapter(), WerkzeugPbkdf2Adapter()], ids=lambda a: a.name)
def test_adapters_share_one_interface(adapter):
    assert isinstance(adapter, PasswordHasher)
    hashed = adapter.hash("Secret123")
    assert hashed != "Secret123" and adapter.owns(hashed)
    assert adapter.verify("Secret123", hashed) and not adapter.verify("wrong", hashed)
    assert verify_any("Secret123", hashed)


def test_user_model_uses_configured_adapter_and_old_hashes_still_verify(monkeypatch):
    old = User()
    old.set_password("Secret123")
    assert old.password_hash.startswith("$2b$")
    monkeypatch.setenv("FITTRACK_PASSWORD_HASHER", "pbkdf2")
    assert current_hasher() is HASHERS["pbkdf2"]
    new = User()
    new.set_password("Secret123")
    assert new.password_hash.startswith("pbkdf2:")
    assert old.verify_password("Secret123") and new.verify_password("Secret123")
    assert not new.verify_password("nope") and not User(password_hash="garbage").verify_password("x")


def test_strategy_rules_are_interchangeable():
    assert [r.rule_id for r in RULES] == ["SR-01", "SR-02", "SR-03", "SR-04"]
    assert all(isinstance(r, SmartRule) for r in RULES)

    class AlwaysRule(SmartRule):
        rule_id = "SR-04"

        def evaluate(self, user, today):
            from app.services.coach_service import Suggestion
            return Suggestion("SR-04", "test", "because")

    assert AlwaysRule().evaluate(None, None).message == "test"
