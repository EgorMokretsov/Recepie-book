"""The ProductCatalog port and the composition root of the cart (practice 6, variant 6)."""

from __future__ import annotations

import re

from app.context import get_db
from app.integrations.vkusvill import VkusvillClient, VkusvillError
from app.ports import CatalogError, ProductCatalog
from app.services import cart_service

RECIPE = {
    "name": "Сырники",
    "ingredients": "молоко, сахар",
    "instructions": "Смешать и пожарить.",
    "difficulty_level": "easy",
}


class InMemoryCatalog:
    """A second adapter of the port: no network, no MCP, predictable answers."""

    def __init__(self) -> None:
        self.searches: list[str] = []
        self.carts: list[list[dict]] = []

    def search(self, query: str, limit: int = 3) -> list[dict]:
        self.searches.append(query)
        product_id = 1 if query == "молоко" else 2
        return [{"id": product_id, "name": f"{query} 900 мл", "price": {"current": 99.0}}]

    def cart_link(self, products) -> str:
        self.carts.append(list(products))
        return "https://example.test/cart"


def test_vkusvill_client_satisfies_the_product_catalog_port() -> None:
    catalog = VkusvillClient("https://mcp.example/mcp", opener=lambda *args, **kwargs: None)
    assert isinstance(catalog, ProductCatalog)


def test_vkusvill_error_is_a_catalog_error() -> None:
    """The service catches the port error, so an adapter error stays compatible."""
    assert issubclass(VkusvillError, CatalogError)


def test_build_cart_works_with_any_catalog(db_app_factory) -> None:
    """The service receives the port, not a concrete MCP client."""
    app = db_app_factory(VKUSVILL_MCP_ENABLED="true")
    client = app.test_client()

    registered = client.post(
        "/register",
        json={"username": "catalog", "email": "catalog@example.com", "password": "secret123"},
    )
    assert registered.status_code == 201
    user_id = registered.get_json()["user_id"]
    login = client.post("/login", json={"email": "catalog@example.com", "password": "secret123"})
    assert login.status_code == 200

    created = client.post("/recipes", json=RECIPE)
    assert created.status_code == 201
    match = re.fullmatch(r"Recipe (\d+) added successfully", created.get_json()["message"])
    assert match
    recipe_id = int(match.group(1))

    catalog = InMemoryCatalog()
    answer = cart_service.build_cart(
        get_db(app),
        user_id,
        {"recipe_id": recipe_id},
        app.config["SETTINGS"],
        catalog=catalog,
    )

    assert answer["link"] == "https://example.test/cart"
    assert [item["ingredient"] for item in answer["matched"]] == ["молоко", "сахар"]
    assert len(catalog.carts) == 1
    assert len(catalog.carts[0]) == 2
    assert catalog.searches == ["молоко", "сахар"]
