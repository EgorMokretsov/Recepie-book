"""Own recipes: ``/profile/recipes`` (sprint 5, task 6).

A user recipe is created with grams, appears in the shared catalogue and search, and can
be changed or deleted only by its author.  A foreign or imported recipe is invisible to
the owner routes and answers 404, not 403.
"""

from __future__ import annotations

RECIPE = {
    "name": "Домашние сырники",
    "ingredients": [
        {"name": "творог", "grams": 400},
        {"name": "яйцо", "grams": 50},
        {"name": "мука", "grams": 30},
    ],
    "instructions": "Смешать, слепить и пожарить.",
    "difficulty_level": "easy",
    "cooking_time_minutes": 20,
    "servings": 2,
}

IMPORTED = {
    "name": "Общий рецепт",
    "ingredients": "молоко, сахар",
    "instructions": "Сварить.",
    "difficulty_level": "easy",
}


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create(client, token: str, payload: dict = RECIPE) -> dict:
    response = client.post("/profile/recipes", json=payload, headers=_auth(token))
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def test_creating_an_owned_recipe_stores_grams_and_shows_it_in_the_catalogue(
    db_client, register_user, db
):
    """The recipe comes back with its ingredient list and is visible in ``GET /recipes``."""
    _, token = register_user()
    body = _create(db_client, token)

    assert body["name"] == "Домашние сырники"
    assert [item["name"] for item in body["ingredient_list"]] == ["творог", "яйцо", "мука"]
    assert [item["quantity"] for item in body["ingredient_list"]] == ["400 г", "50 г", "30 г"]
    assert body["servings"] == 2
    assert body["cooking_time_minutes"] == 20

    recipe_id = body["id"]
    assert db.fetch_one("SELECT owner_id FROM recipes WHERE id = %s", (recipe_id,))["owner_id"]
    assert (
        db.fetch_one(
            "SELECT count(*) AS rows FROM recipe_ingredients WHERE recipe_id = %s", (recipe_id,)
        )["rows"]
        == 3
    )

    # The shared catalogue and the search see the recipe: the flat ingredient text is
    # built from the gram rows, so the ML module and the cart work with it as well.
    listed = db_client.get(f"/recipes/{recipe_id}")
    assert listed.status_code == 200
    names = [recipe["name"] for recipe in db_client.get("/recipes?search=сырники").get_json()]
    assert names == ["Домашние сырники"]


def test_own_list_shows_only_recipes_of_the_token_owner(db_client, register_user):
    """A second user does not see the first one's recipes in ``/profile/recipes``."""
    _, token = register_user()
    _, other_token = register_user(email="other@example.com")
    _create(db_client, token)

    own = db_client.get("/profile/recipes", headers=_auth(token)).get_json()
    assert [recipe["name"] for recipe in own] == ["Домашние сырники"]

    other = db_client.get("/profile/recipes", headers=_auth(other_token)).get_json()
    assert other == []


def test_updating_replaces_the_ingredient_list(db_client, register_user, db):
    """A PUT rewrites the grams and removes the rows that are no longer in the recipe."""
    _, token = register_user()
    recipe_id = _create(db_client, token)["id"]

    updated = db_client.put(
        f"/profile/recipes/{recipe_id}",
        json={
            "name": "Сырники с изюмом",
            "ingredients": [{"name": "творог", "grams": 500}],
            "instructions": "Добавить изюм.",
        },
        headers=_auth(token),
    )
    assert updated.status_code == 200, updated.get_json()
    body = updated.get_json()
    assert body["name"] == "Сырники с изюмом"
    assert [item["name"] for item in body["ingredient_list"]] == ["творог"]
    assert body["ingredient_list"][0]["quantity"] == "500 г"
    rows = db.fetch_all(
        "SELECT ingredient_name FROM recipe_ingredients WHERE recipe_id = %s", (recipe_id,)
    )
    assert [row["ingredient_name"] for row in rows] == ["творог"]


def test_a_foreign_recipe_cannot_be_changed_or_deleted(db_client, register_user):
    """The owner endpoint reports 404 for somebody else's recipe and does not touch it."""
    _, token = register_user()
    _, other_token = register_user(email="other@example.com")
    recipe_id = _create(db_client, token)["id"]

    assert (
        db_client.put(
            f"/profile/recipes/{recipe_id}", json=RECIPE, headers=_auth(other_token)
        ).status_code
        == 404
    )
    assert (
        db_client.delete(f"/profile/recipes/{recipe_id}", headers=_auth(other_token)).status_code
        == 404
    )
    assert db_client.get(f"/recipes/{recipe_id}").status_code == 200


def test_an_imported_recipe_is_not_editable_through_the_owner_routes(db_client, register_user):
    """A recipe without an owner (POST /recipes, importer) is not a user recipe."""
    _, token = register_user()
    created = db_client.post("/recipes", json=IMPORTED)
    assert created.status_code == 201

    recipe_id = db_client.get("/recipes?search=Общий").get_json()[0]["id"]
    assert (
        db_client.put(
            f"/profile/recipes/{recipe_id}", json=RECIPE, headers=_auth(token)
        ).status_code
        == 404
    )
    assert (
        db_client.delete(f"/profile/recipes/{recipe_id}", headers=_auth(token)).status_code == 404
    )


def test_deleting_an_owned_recipe(db_client, register_user):
    """DELETE removes the recipe and the second call is a 404."""
    _, token = register_user()
    recipe_id = _create(db_client, token)["id"]

    deleted = db_client.delete(f"/profile/recipes/{recipe_id}", headers=_auth(token))
    assert deleted.status_code == 200
    assert deleted.get_json() == {"message": f"Recipe {recipe_id} deleted"}
    assert db_client.get(f"/recipes/{recipe_id}").status_code == 404
    assert (
        db_client.delete(f"/profile/recipes/{recipe_id}", headers=_auth(token)).status_code == 404
    )


def test_owner_routes_require_a_token_and_validate_the_body(db_client, register_user):
    """401 without a token, 400 for a broken ingredient list, no database row created."""
    _, token = register_user()
    assert db_client.get("/profile/recipes").status_code == 401
    assert db_client.post("/profile/recipes", json=RECIPE).status_code == 401

    cases = [
        {"name": "Без ингредиентов", "ingredients": []},
        {"name": "Без поля ингредиентов"},
        {"name": "Ноль граммов", "ingredients": [{"name": "соль", "grams": 0}]},
        {"name": "Не число", "ingredients": [{"name": "соль", "grams": "много"}]},
        {
            "name": "Дубликат",
            "ingredients": [{"name": "соль", "grams": 1}, {"name": "Соль", "grams": 2}],
        },
        {
            "name": "Слишком много",
            "ingredients": [{"name": f"продукт {index}", "grams": 1} for index in range(51)],
        },
    ]
    for payload in cases:
        response = db_client.post("/profile/recipes", json=payload, headers=_auth(token))
        assert response.status_code == 400, payload
    assert db_client.get("/recipes?search=соль").get_json() == []


def test_the_recipe_works_with_only_required_fields(db_client, register_user):
    """``instructions``, time and servings are optional; the ingredient grams are not."""
    _, token = register_user()
    body = _create(
        db_client,
        token,
        {"name": "Простые тосты", "ingredients": [{"name": "хлеб", "grams": 100}]},
    )
    assert body["instructions"] is None
    assert body["servings"] is None
    assert body["cooking_time_minutes"] is None
    assert body["ingredient_list"][0]["quantity"] == "100 г"
