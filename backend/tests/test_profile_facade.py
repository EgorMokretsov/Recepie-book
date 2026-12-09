"""Tests of the preference profile facade (practice 6, variant 7)."""

from __future__ import annotations

import re

import pytest

from app.errors import Unauthorized
from app.services import profile_facade

RECIPE = {
    "name": "Сырники",
    "ingredients": "молоко, сахар",
    "instructions": "Смешать и пожарить.",
    "difficulty_level": "easy",
}


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_recipe(client, name: str = "Сырники") -> int:
    response = client.post("/recipes", json={**RECIPE, "name": name})
    assert response.status_code == 201
    match = re.fullmatch(r"Recipe (\d+) added successfully", response.get_json()["message"])
    assert match
    return int(match.group(1))


def test_facade_assembles_ratings_totals_and_allergies(db_client, db, register_user):
    user_id, token = register_user()
    liked = _create_recipe(db_client, "Сырники")
    disliked = _create_recipe(db_client, "Омлет")

    assert (
        db_client.put(
            f"/recipes/{liked}/rating", json={"value": "like"}, headers=_auth(token)
        ).status_code
        == 200
    )
    assert (
        db_client.put(
            f"/recipes/{disliked}/rating", json={"value": "dislike"}, headers=_auth(token)
        ).status_code
        == 200
    )
    assert (
        db_client.post(
            "/user_preferences",
            json={"user_id": user_id, "allergies": ["peanuts", "milk"]},
        ).status_code
        == 200
    )

    profile = profile_facade.preferences(db, user_id)

    assert profile["liked"] == 1
    assert profile["disliked"] == 1
    assert profile["allergies"] == ["peanuts", "milk"]
    assert {entry["recipe_name"] for entry in profile["ratings"]} == {"Сырники", "Омлет"}
    assert all("created_at" in entry for entry in profile["ratings"])


def test_facade_falls_back_to_the_text_column_of_the_user(db_client, db, register_user):
    user_id, _ = register_user()
    db.execute("UPDATE users SET allergies = %s WHERE id = %s", ("peanuts, milk", user_id))

    profile = profile_facade.preferences(db, user_id)

    assert profile["allergies"] == ["peanuts", "milk"]


def test_normalized_allergies_win_over_the_text_column(db_client, db, register_user):
    user_id, _ = register_user()
    db_client.post(
        "/user_preferences",
        json={"user_id": user_id, "allergies": ["nuts"]},
    )
    db.execute("UPDATE users SET allergies = %s WHERE id = %s", ("peanuts", user_id))

    profile = profile_facade.preferences(db, user_id)

    assert profile["allergies"] == ["nuts"]


def test_facade_rejects_a_user_that_does_not_exist(db):
    with pytest.raises(Unauthorized):
        profile_facade.preferences(db, 999999)
