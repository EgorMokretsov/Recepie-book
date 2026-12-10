"""Recipe ratings and the preference profile (sprint 5, task 1).

``PUT/DELETE/GET /recipes/{id}/rating`` store one decision of the token owner about one
recipe; ``GET /profile/preferences`` returns the decisions with the allergies.  The
recommendation tests at the bottom check the effect: a disliked recipe is not offered
again, a liked one overtakes an equally covered candidate.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

TOMORROW = date.today() + timedelta(days=1)

RECIPE = {
    "ingredients": "milk, sugar, flour",
    "instructions": "Mix everything and cook.",
    "difficulty_level": "easy",
}


def _auth(token: str) -> dict:
    """Headers of an authenticated request."""
    return {"Authorization": f"Bearer {token}"}


def _create_recipe(client, name: str, ingredients: str = RECIPE["ingredients"]) -> int:
    """Create a recipe through the API and return its id."""
    response = client.post("/recipes", json={**RECIPE, "name": name, "ingredients": ingredients})
    assert response.status_code == 201, response.get_json()
    match = re.fullmatch(r"Recipe (\d+) added successfully", response.get_json()["message"])
    assert match, response.get_json()
    return int(match.group(1))


def _add_fridge(client, token: str, product: str = "milk") -> None:
    """Put one fresh product into the fridge of the token owner."""
    response = client.post(
        "/profile/fridge",
        json={"product_name": product, "expiration_date": TOMORROW.isoformat(), "quantity": 1},
        headers=_auth(token),
    )
    assert response.status_code == 201, response.get_json()


def test_rating_is_idempotent_and_visible(db_client, register_user, db):
    """Like, change to dislike, remove: always one row, the value is what was sent."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client, "Milk soup")

    empty = db_client.get(f"/recipes/{recipe_id}/rating", headers=_auth(token))
    assert empty.status_code == 200
    assert empty.get_json() == {"recipe_id": recipe_id, "value": None}

    liked = db_client.put(
        f"/recipes/{recipe_id}/rating", json={"value": "like"}, headers=_auth(token)
    )
    assert liked.status_code == 200
    body = liked.get_json()
    assert body["recipe_id"] == recipe_id
    assert body["value"] == "like"
    assert body["created_at"]
    assert db.fetch_one("SELECT count(*) AS rows FROM recipe_ratings")["rows"] == 1

    changed = db_client.put(
        f"/recipes/{recipe_id}/rating", json={"value": "dislike"}, headers=_auth(token)
    )
    assert changed.status_code == 200
    assert changed.get_json()["value"] == "dislike"
    # The unique pair turns the second PUT into an update, not into a second row.
    assert db.fetch_one("SELECT count(*) AS rows FROM recipe_ratings")["rows"] == 1

    current = db_client.get(f"/recipes/{recipe_id}/rating", headers=_auth(token))
    assert current.get_json() == {"recipe_id": recipe_id, "value": "dislike"}

    removed = db_client.delete(f"/recipes/{recipe_id}/rating", headers=_auth(token))
    assert removed.status_code == 200
    assert removed.get_json() == {"message": f"Rating of recipe {recipe_id} removed"}
    assert db_client.get(f"/recipes/{recipe_id}/rating", headers=_auth(token)).get_json() == {
        "recipe_id": recipe_id,
        "value": None,
    }

    # A second DELETE has nothing to remove: the row is reported as missing.
    assert db_client.delete(f"/recipes/{recipe_id}/rating", headers=_auth(token)).status_code == 404


def test_rating_validates_the_value_and_the_recipe(db_client, register_user):
    """400 for a value outside like/dislike, 404 for an unknown recipe, 401 without a token."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client, "Milk soup")

    assert (
        db_client.put(
            f"/recipes/{recipe_id}/rating", json={"value": "meh"}, headers=_auth(token)
        ).status_code
        == 400
    )
    assert (
        db_client.put(
            f"/recipes/{recipe_id}/rating", json={"value": 1}, headers=_auth(token)
        ).status_code
        == 400
    )
    assert (
        db_client.put(f"/recipes/{recipe_id}/rating", json={}, headers=_auth(token)).status_code
        == 400
    )
    assert (
        db_client.put(
            "/recipes/999999/rating", json={"value": "like"}, headers=_auth(token)
        ).status_code
        == 404
    )
    assert db_client.put(f"/recipes/{recipe_id}/rating", json={"value": "like"}).status_code == 401
    assert db_client.get(f"/recipes/{recipe_id}/rating").status_code == 401


def test_preferences_show_only_the_ratings_of_the_token_owner(db_client, register_user, db):
    """Counts, names and allergies of one user; another user sees an empty profile."""
    user_id, token = register_user()
    _, other_token = register_user(email="other@example.com")
    liked_recipe = _create_recipe(db_client, "Milk soup")
    disliked_recipe = _create_recipe(db_client, "Flour soup")

    db_client.put(f"/recipes/{liked_recipe}/rating", json={"value": "like"}, headers=_auth(token))
    db_client.put(
        f"/recipes/{disliked_recipe}/rating", json={"value": "dislike"}, headers=_auth(token)
    )
    db_client.post("/user_preferences", json={"user_id": user_id, "allergies": ["peanuts", "milk"]})

    response = db_client.get("/profile/preferences", headers=_auth(token))
    assert response.status_code == 200
    body = response.get_json()
    assert body["liked"] == 1
    assert body["disliked"] == 1
    assert body["allergies"] == ["peanuts", "milk"]
    assert body["preferences"] == []
    # Newest first: the dislike was stored last.
    assert [item["recipe_id"] for item in body["ratings"]] == [disliked_recipe, liked_recipe]
    assert body["ratings"][0]["recipe_name"] == "Flour soup"
    assert body["ratings"][0]["value"] == "dislike"
    assert body["ratings"][0]["created_at"]

    other = db_client.get("/profile/preferences", headers=_auth(other_token))
    assert other.get_json() == {
        "liked": 0,
        "disliked": 0,
        "allergies": [],
        "preferences": [],
        "ratings": [],
    }


def test_recommendations_exclude_disliked_recipes_and_prefer_liked_ones(db_client, register_user):
    """A like overtakes an equally covered neighbour; a dislike removes the recipe."""
    _, token = register_user()
    first = _create_recipe(db_client, "Milk soup")
    second = _create_recipe(db_client, "Milk porridge")
    _add_fridge(db_client, token, "milk")

    initial = db_client.get("/recommend_recipes", headers=_auth(token)).get_json()
    assert [recipe["id"] for recipe in initial["recipes"]] == [first, second]

    db_client.put(f"/recipes/{second}/rating", json={"value": "like"}, headers=_auth(token))
    liked = db_client.get("/recommend_recipes", headers=_auth(token)).get_json()
    assert [recipe["id"] for recipe in liked["recipes"]] == [second, first]

    db_client.put(f"/recipes/{first}/rating", json={"value": "dislike"}, headers=_auth(token))
    disliked = db_client.get("/recommend_recipes", headers=_auth(token)).get_json()
    assert [recipe["id"] for recipe in disliked["recipes"]] == [second]

    db_client.put(f"/recipes/{second}/rating", json={"value": "dislike"}, headers=_auth(token))
    nothing = db_client.get("/recommend_recipes", headers=_auth(token)).get_json()
    assert nothing["recipes"] == []
    assert "disliked" in nothing["message"]


def test_update_profile_replaces_lists_and_returns_the_profile(db_client, register_user, db):
    """PUT /profile/preferences takes the owner from the token and returns fresh data."""
    user_id, token = register_user()

    response = db_client.put(
        "/profile/preferences",
        json={"allergies": ["nuts", "milk"], "preferences": ["vegan", "soup"]},
        headers=_auth(token),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["allergies"] == ["nuts", "milk"]
    assert body["preferences"] == ["vegan", "soup"]
    stored = db.fetch_one("SELECT allergies, preferences FROM users WHERE id = %s", (user_id,))
    assert stored["allergies"] == "nuts, milk"
    assert stored["preferences"] == "vegan, soup"
    normalized = db.fetch_all(
        "SELECT allergy_name FROM user_allergy_preferences WHERE user_id = %s ORDER BY id",
        (user_id,),
    )
    assert [row["allergy_name"] for row in normalized] == ["nuts", "milk"]

    cleared = db_client.put("/profile/preferences", json={"allergies": []}, headers=_auth(token))
    assert cleared.status_code == 200
    assert cleared.get_json()["allergies"] == []
    assert cleared.get_json()["preferences"] == []


def test_update_profile_requires_a_token_and_valid_lists(db_client, register_user):
    _, token = register_user()

    assert db_client.put("/profile/preferences", json={"allergies": []}).status_code == 401
    assert (
        db_client.put(
            "/profile/preferences", json={"allergies": "nuts"}, headers=_auth(token)
        ).status_code
        == 400
    )
