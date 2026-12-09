"""``POST /cart_link``: the Vkusvill cart of the missing ingredients (sprint 5, task 5).

The external MCP server is never called here: the tests replace the catalog adapter at the
composition root with a fake, the same approach the importer uses for its network seam.
The service itself depends on the ``ProductCatalog`` port, so the fake needs no MCP
knowledge.  That keeps the run offline and deterministic while still checking the whole
path: recipe, fridge, matching, quantities, link and error answers.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

import pytest

from app.api import cart as cart_api
from app.integrations.vkusvill import VkusvillError

TOMORROW = date.today() + timedelta(days=1)

MILK = {
    "id": 36296,
    "name": "Молоко 2,5% в бутылке, 900&nbsp;мл",
    "price": {"current": 100.0},
    "url": "https://vkusvill.ru/goods/milk",
}
SUGAR = {
    "id": 111,
    "name": "Сахар-песок, 1 кг",
    "price": {"current": 80},
    "url": None,
}

PRODUCTS = {"молоко": [MILK], "сахар": [SUGAR]}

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
    assert response.status_code == 201, response.get_json()
    match = re.fullmatch(r"Recipe (\d+) added successfully", response.get_json()["message"])
    assert match, response.get_json()
    return int(match.group(1))


class FakeClient:
    """Stands in for ``VkusvillClient``: records calls, answers from ``PRODUCTS``."""

    calls: list[tuple[str, object]] = []
    fail: str | None = None
    mode: str = "normal"

    def __init__(self, url: str, *, timeout: int = 10) -> None:
        self.url = url
        self.timeout = timeout

    def search(self, query: str, limit: int = 3) -> list[dict]:
        FakeClient.calls.append(("search", query))
        if FakeClient.fail == "search":
            raise VkusvillError("search failed")
        if FakeClient.mode == "none":
            return []
        if FakeClient.mode == "milk_missing" and query == "молоко":
            return []
        return PRODUCTS.get(query, [])

    def cart_link(self, products: list[dict]) -> str:
        FakeClient.calls.append(("cart", products))
        if FakeClient.fail == "cart":
            raise VkusvillError("cart failed")
        return "https://vkusvill.ru/mobile?basket&share=test"


@pytest.fixture()
def fake_client(monkeypatch):
    """Replace the catalog adapter of the composition root and reset its state."""
    FakeClient.calls = []
    FakeClient.fail = None
    FakeClient.mode = "normal"
    monkeypatch.setattr(cart_api, "VkusvillClient", FakeClient)
    return FakeClient


@pytest.fixture()
def cart_client(db_app_factory):
    """Client of an application with the Vkusvill integration switched on."""
    return db_app_factory(VKUSVILL_MCP_ENABLED="true").test_client()


def test_the_integration_is_off_by_default(db_client, register_user):
    """Without the flag the endpoint answers 503 and does not call the service."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)

    response = db_client.post("/cart_link", json={"recipe_id": recipe_id}, headers=_auth(token))
    assert response.status_code == 503
    assert "disabled" in response.get_json()["error"]


def test_cart_link_requires_a_token_and_a_known_recipe(cart_client, db_client, register_user):
    _, token = register_user()
    assert cart_client.post("/cart_link", json={"recipe_id": 1}).status_code == 401

    assert (
        cart_client.post("/cart_link", json={"recipe_id": 999999}, headers=_auth(token)).status_code
        == 404
    )
    recipe_id = _create_recipe(db_client)
    assert (
        cart_client.post(
            "/cart_link", json={"recipe_id": recipe_id, "servings": 0}, headers=_auth(token)
        ).status_code
        == 400
    )


def test_cart_link_matches_products_and_returns_the_link(
    cart_client, db_client, register_user, fake_client
):
    """Both missing ingredients are found, the cart link is returned with the products."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)

    response = cart_client.post("/cart_link", json={"recipe_id": recipe_id}, headers=_auth(token))
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["link"] == "https://vkusvill.ru/mobile?basket&share=test"
    assert sorted(item["ingredient"] for item in body["matched"]) == ["молоко", "сахар"]
    assert body["unmatched"] == []
    milk = next(item for item in body["matched"] if item["ingredient"] == "молоко")
    assert milk["product_id"] == MILK["id"]
    assert milk["price"] == 100.0
    assert milk["quantity"] == 1
    # HTML entities of the source are decoded for the client.
    assert milk["product_name"] == "Молоко 2,5% в бутылке, 900 мл"

    cart = next(call for call in fake_client.calls if call[0] == "cart")[1]
    assert {item["id"] for item in cart} == {MILK["id"], SUGAR["id"]}


def test_products_already_in_the_fridge_are_not_ordered(
    cart_client, db_client, register_user, fake_client
):
    """Milk is in the fridge, so the cart contains sugar only."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)
    fridge = cart_client.post(
        "/profile/fridge",
        json={"product_name": "молоко", "expiration_date": TOMORROW.isoformat(), "quantity": 1},
        headers=_auth(token),
    )
    assert fridge.status_code == 201, fridge.get_json()

    response = cart_client.post("/cart_link", json={"recipe_id": recipe_id}, headers=_auth(token))
    body = response.get_json()
    assert [item["ingredient"] for item in body["matched"]] == ["сахар"]
    assert body["unmatched"] == []
    assert all(key != "молоко" for key, _ in fake_client.calls if key == "search")


def test_an_unmatched_ingredient_is_reported(cart_client, db_client, register_user, fake_client):
    """No product for milk: it lands in unmatched, sugar still creates the cart."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)
    fake_client.mode = "milk_missing"

    response = cart_client.post("/cart_link", json={"recipe_id": recipe_id}, headers=_auth(token))
    body = response.get_json()
    assert body["unmatched"] == ["молоко"]
    assert [item["ingredient"] for item in body["matched"]] == ["сахар"]


def test_no_products_means_no_link(cart_client, db_client, register_user, fake_client):
    """Nothing found: the answer has no link and both ingredients are unmatched."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)
    fake_client.mode = "none"

    response = cart_client.post("/cart_link", json={"recipe_id": recipe_id}, headers=_auth(token))
    body = response.get_json()
    assert body["link"] is None
    assert body["matched"] == []
    assert sorted(body["unmatched"]) == ["молоко", "сахар"]


def test_upstream_failure_is_a_bad_gateway(cart_client, db_client, register_user, fake_client):
    """The MCP server is down: 502 with a readable error, not a traceback."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)
    fake_client.fail = "search"

    response = cart_client.post("/cart_link", json={"recipe_id": recipe_id}, headers=_auth(token))
    assert response.status_code == 502
    assert "Vkusvill" in response.get_json()["error"]


def test_quantity_follows_the_chosen_servings(
    cart_client, db_client, register_user, fake_client, db
):
    """1800 г milk for 2 servings, asked for 3 → 2700 г → three packages of 900 мл."""
    _, token = register_user()
    recipe_id = _create_recipe(db_client)
    db.execute("UPDATE recipes SET servings = 2 WHERE id = %s", (recipe_id,))
    db.execute(
        """
        INSERT INTO recipe_ingredients
            (recipe_id, ingredient_name, quantity_text, quantity_value, quantity_unit, sort_order)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (recipe_id, "молоко", "1800 г", 1800, "г", 1),
    )

    response = cart_client.post(
        "/cart_link", json={"recipe_id": recipe_id, "servings": 3}, headers=_auth(token)
    )
    body = response.get_json()
    milk = next(item for item in body["matched"] if item["ingredient"] == "молоко")
    assert milk["quantity"] == 3
    cart = next(call for call in fake_client.calls if call[0] == "cart")[1]
    assert {item["id"]: item["q"] for item in cart}[MILK["id"]] == 3.0
