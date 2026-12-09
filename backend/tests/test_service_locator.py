"""Tests of the per-application service locator (practice 6, variant 2)."""

from __future__ import annotations

import pytest

from app.context import get_db, get_service
from app.locator import ServiceLocator, ServiceNotFound


def test_registered_instance_is_returned() -> None:
    locator = ServiceLocator({"db": "database"})
    assert locator.get("db") == "database"
    assert "db" in locator


def test_duplicate_registration_is_a_programming_error() -> None:
    locator = ServiceLocator()
    locator.register("db", object())
    with pytest.raises(ValueError, match="already registered"):
        locator.register("db", object())


def test_factory_is_called_once() -> None:
    calls: list[int] = []

    def factory() -> str:
        calls.append(1)
        return "built"

    locator = ServiceLocator()
    locator.register_factory("lazy", factory)
    assert locator.get("lazy") == "built"
    assert locator.get("lazy") == "built"
    assert calls == [1]


def test_unknown_service_raises() -> None:
    with pytest.raises(ServiceNotFound, match="missing"):
        ServiceLocator().get("missing")


def test_override_replaces_a_service() -> None:
    locator = ServiceLocator({"db": "real"})
    locator.override("db", "fake")
    assert locator.get("db") == "fake"


def test_application_exposes_services_through_the_locator(app) -> None:
    assert get_service("settings", app) is app.config["SETTINGS"]
    assert get_db(app) is get_service("db", app)
    assert set(app.extensions["services"].names()) >= {"settings", "db", "rate_limiter"}


def test_a_test_can_override_the_database(app) -> None:
    fake = object()
    app.extensions["services"].override("db", fake)
    assert get_db(app) is fake
