"""Tests of the domain event bus and rating observers (practice 6, variant 3)."""

from __future__ import annotations

import re

from app.context import get_service
from app.events import EventBus

RECIPE = {
    "name": "Сырники",
    "ingredients": "молоко, сахар",
    "instructions": "Смешать и пожарить.",
    "difficulty_level": "easy",
}


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_recipe(client) -> int:
    response = client.post("/recipes", json=RECIPE)
    assert response.status_code == 201
    match = re.fullmatch(r"Recipe (\d+) added successfully", response.get_json()["message"])
    assert match
    return int(match.group(1))


def test_the_bus_delivers_to_every_observer_in_order() -> None:
    bus = EventBus()
    calls: list[str] = []
    bus.subscribe("demo", lambda event, payload: calls.append(f"first:{payload['n']}"))
    bus.subscribe("demo", lambda event, payload: calls.append(f"second:{payload['n']}"))

    bus.publish("demo", {"n": 1})

    assert calls == ["first:1", "second:1"]
    assert len(bus.subscribers("demo")) == 2


def test_a_failing_observer_does_not_stop_the_others() -> None:
    bus = EventBus()
    calls: list[str] = []

    def broken(event: str, payload: dict) -> None:
        raise RuntimeError("observer failed")

    bus.subscribe("demo", broken)
    bus.subscribe("demo", lambda event, payload: calls.append("ok"))

    bus.publish("demo", {})

    assert calls == ["ok"]


def test_publishing_without_observers_is_a_noop() -> None:
    EventBus().publish("nobody-listens", {"n": 1})


def test_the_application_bus_has_the_default_log_observer(db_app) -> None:
    bus = get_service("events", db_app)
    assert bus.subscribers("recipe.rated")
    assert bus.subscribers("recipe.rating_removed")


def test_rating_publishes_an_event_for_observers(db_client, db_app, register_user) -> None:
    user_id, token = register_user()
    recipe_id = _create_recipe(db_client)
    bus = get_service("events", db_app)
    seen: list[tuple[str, dict]] = []
    bus.subscribe("recipe.rated", lambda event, payload: seen.append((event, payload)))

    response = db_client.put(
        f"/recipes/{recipe_id}/rating", json={"value": "like"}, headers=_auth(token)
    )

    assert response.status_code == 200
    assert seen == [
        (
            "recipe.rated",
            {"user_id": user_id, "recipe_id": recipe_id, "value": "like"},
        )
    ]


def test_removing_a_rating_publishes_an_event(db_client, db_app, register_user) -> None:
    user_id, token = register_user()
    recipe_id = _create_recipe(db_client)
    db_client.put(f"/recipes/{recipe_id}/rating", json={"value": "dislike"}, headers=_auth(token))
    bus = get_service("events", db_app)
    seen: list[dict] = []
    bus.subscribe("recipe.rating_removed", lambda event, payload: seen.append(payload))

    assert db_client.delete(f"/recipes/{recipe_id}/rating", headers=_auth(token)).status_code == 200

    assert seen == [{"user_id": user_id, "recipe_id": recipe_id}]


def test_a_broken_observer_does_not_break_the_rating_endpoint(
    db_client, db_app, register_user
) -> None:
    _, token = register_user()
    recipe_id = _create_recipe(db_client)
    bus = get_service("events", db_app)

    def broken(event: str, payload: dict) -> None:
        raise RuntimeError("analytics is down")

    bus.subscribe("recipe.rated", broken)

    response = db_client.put(
        f"/recipes/{recipe_id}/rating", json={"value": "like"}, headers=_auth(token)
    )

    assert response.status_code == 200
