"""Tests of the cart response builder (practice 6, variant 9)."""

from __future__ import annotations

from app.services.cart_builder import CartBuilder


def test_builder_assembles_matched_unmatched_and_link() -> None:
    builder = CartBuilder()
    builder.add(
        ingredient="молоко",
        product_id=1,
        product_name="Молоко 900 мл",
        quantity=2.0,
        price=100.0,
        url="https://vkusvill.ru/goods/milk",
    )
    builder.add(
        ingredient="сахар",
        product_id=2,
        product_name="Сахар 1 кг",
        quantity=1.0,
        price=80.0,
    )
    builder.skip("соль")
    builder.set_link("https://vkusvill.ru/mobile?basket&share=1")

    assert builder.build() == {
        "message": "Cart with 2 product(s) is ready",
        "link": "https://vkusvill.ru/mobile?basket&share=1",
        "matched": [
            {
                "ingredient": "молоко",
                "product_id": 1,
                "product_name": "Молоко 900 мл",
                "price": 100.0,
                "url": "https://vkusvill.ru/goods/milk",
                "quantity": 2.0,
            },
            {
                "ingredient": "сахар",
                "product_id": 2,
                "product_name": "Сахар 1 кг",
                "price": 80.0,
                "url": None,
                "quantity": 1.0,
            },
        ],
        "unmatched": ["соль"],
    }


def test_builder_without_products_reports_them_as_unmatched() -> None:
    builder = CartBuilder()
    builder.skip("соль")
    builder.skip("перец")

    assert builder.build() == {
        "message": "Vkusvill has no products for the missing ingredients",
        "link": None,
        "matched": [],
        "unmatched": ["соль", "перец"],
    }


def test_products_are_returned_as_a_copy() -> None:
    builder = CartBuilder()
    builder.add(
        ingredient="молоко",
        product_id=1,
        product_name="Молоко 900 мл",
        quantity=1.0,
    )
    products = builder.products
    products.append({"id": 99, "q": 1.0})

    assert builder.products == [{"id": 1, "q": 1.0}]


def test_link_can_be_set_after_the_products() -> None:
    builder = CartBuilder()
    builder.add(
        ingredient="молоко",
        product_id=1,
        product_name="Молоко 900 мл",
        quantity=1.0,
    )
    assert builder.build()["link"] is None

    builder.set_link("https://example.test/cart")

    assert builder.build()["link"] == "https://example.test/cart"
