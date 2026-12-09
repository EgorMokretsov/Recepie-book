"""Builder of the ``POST /cart_link`` response (practice 6, variant 9).

``cart_service.build_cart`` used to grow three parallel lists (``matched``,
``unmatched``, ``products``) and then assemble the answer in several return statements.
The builder gives the construction one object: every matched ingredient adds a line and a
product, every skipped ingredient adds only a name, and ``build()`` produces the response
body in one place.
"""

from __future__ import annotations

from typing import Any


class CartBuilder:
    """Collects the matched and unmatched ingredients of one cart."""

    def __init__(self) -> None:
        self._matched: list[dict] = []
        self._unmatched: list[str] = []
        self._products: list[dict] = []
        self._link: str | None = None

    @property
    def products(self) -> list[dict]:
        """Products ready for ``catalog.cart_link`` (a copy: the caller cannot mutate)."""
        return [dict(product) for product in self._products]

    @property
    def matched(self) -> list[dict]:
        """Matched ingredient lines."""
        return [dict(line) for line in self._matched]

    @property
    def unmatched(self) -> list[str]:
        """Ingredients for which the catalogue has no product."""
        return list(self._unmatched)

    def add(
        self,
        *,
        ingredient: str,
        product_id: int,
        product_name: str,
        quantity: float,
        price: float | None = None,
        url: Any = None,
    ) -> None:
        """Add one matched ingredient and the product that will go to the cart."""
        self._matched.append(
            {
                "ingredient": ingredient,
                "product_id": int(product_id),
                "product_name": product_name,
                "price": price,
                "url": url,
                "quantity": quantity,
            }
        )
        self._products.append({"id": int(product_id), "q": quantity})

    def skip(self, ingredient: str) -> None:
        """Remember an ingredient without a product."""
        self._unmatched.append(ingredient)

    def set_link(self, link: str) -> None:
        """Store the shareable cart link created after all products are collected."""
        self._link = link

    def build(self) -> dict:
        """Return the response body of ``/cart_link``."""
        if not self._products:
            return {
                "message": "Vkusvill has no products for the missing ingredients",
                "link": None,
                "matched": [],
                "unmatched": self.unmatched,
            }
        return {
            "message": f"Cart with {len(self._matched)} product(s) is ready",
            "link": self._link,
            "matched": self.matched,
            "unmatched": self.unmatched,
        }
