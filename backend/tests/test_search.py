"""Search of ``GET /recipes?search=`` (sprint 5, task 3).

The query is a plain substring of the recipe name or of the ingredient text, matching
without case and without the letter «ё».  ``%`` and ``_`` are ordinary characters, and
the value never reaches SQL as a string: the tests cover the LIKE-escape and a plain
injection attempt as well.
"""

from __future__ import annotations

RECIPES = [
    {
        "name": "Молочная каша",
        "ingredients": "молоко, сахар, рис",
        "instructions": "Сварить.",
        "difficulty_level": "easy",
    },
    {
        "name": "Омлет",
        "ingredients": "яйца, молоко, соль",
        "instructions": "Пожарить.",
        "difficulty_level": "easy",
    },
    {
        "name": "Салат из свёклы",
        "ingredients": "свёкла, сыр, чеснок",
        "instructions": "Нарезать.",
        "difficulty_level": "easy",
    },
    {
        "name": "Паста 100%",
        "ingredients": "макароны, томат",
        "instructions": "Сварить.",
        "difficulty_level": "easy",
    },
]


def _fill(client) -> None:
    for recipe in RECIPES:
        response = client.post("/recipes", json=recipe)
        assert response.status_code == 201, response.get_json()


def _names(client, query_string: str = "") -> list[str]:
    response = client.get(f"/recipes?search={query_string}")
    assert response.status_code == 200, response.get_json()
    return [recipe["name"] for recipe in response.get_json()]


def test_search_matches_a_name_and_an_ingredient(db_client):
    """One query finds a recipe by its name and another by an ingredient."""
    _fill(db_client)

    assert "Молочная каша" in _names(db_client, "каша")
    # "молоко" is in the name of one recipe and in the ingredients of two.
    assert sorted(_names(db_client, "молоко")) == ["Молочная каша", "Омлет"]


def test_search_ignores_case_and_yo(db_client):
    """«ё» and «е», upper and lower case are the same letter for the search."""
    _fill(db_client)

    assert _names(db_client, "КАША") == ["Молочная каша"]
    # The recipe is stored with «ё»; the user types «е».
    assert _names(db_client, "свекла") == ["Салат из свёклы"]
    assert _names(db_client, "свёкла") == ["Салат из свёклы"]


def test_empty_search_returns_the_catalogue(db_client):
    """An absent or blank ``search`` is a normal page, not an empty answer."""
    _fill(db_client)

    expected = [recipe["name"] for recipe in RECIPES]
    assert _names(db_client) == expected
    # "%20" is a space: it is trimmed, so the answer is the same catalogue page.
    assert _names(db_client, "%20") == expected


def test_like_wildcards_are_escaped(db_client):
    """``%`` and ``_`` are literal characters: the user cannot widen the query."""
    _fill(db_client)

    assert _names(db_client, "100%25") == ["Паста 100%"]
    assert _names(db_client, "%25") == ["Паста 100%"]
    # A bare underscore would match any character if it were not escaped.
    assert _names(db_client, "_") == []


def test_search_is_not_sql_injection(db_client):
    """The query is a parameter, so the attempt returns nothing instead of every row."""
    _fill(db_client)

    assert _names(db_client, "%27%20OR%201%3D1%20--") == []


def test_search_is_paginated(db_client):
    """Search honours limit/offset and keeps the stable id order."""
    _fill(db_client)

    first = db_client.get("/recipes?search=молоко&limit=1&offset=0").get_json()
    second = db_client.get("/recipes?search=молоко&limit=1&offset=1").get_json()
    assert [recipe["name"] for recipe in first] == ["Молочная каша"]
    assert [recipe["name"] for recipe in second] == ["Омлет"]


def test_too_long_search_is_a_bad_request(db_client):
    """The limit of openapi.yaml (200) is enforced before the database is touched."""
    response = db_client.get(f"/recipes?search={'a' * 201}")
    assert response.status_code == 400
    assert "200" in response.get_json()["error"]
