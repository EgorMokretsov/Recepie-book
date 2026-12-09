"""Ports of the application: the interfaces the business logic depends on.

A port is deliberately small: it names only what the service uses, so a test or a second
provider can implement it without knowing the rest of the system.  Adapters live in
``app/integrations`` and are wired in the composition root (``app/api/cart.py``).
"""

from __future__ import annotations

from typing import Protocol, Sequence, runtime_checkable


class CatalogError(RuntimeError):
    """A product catalog cannot answer a search or create a cart link."""


@runtime_checkable
class ProductCatalog(Protocol):
    """Products of an online store: search by text and a shareable cart link."""

    def search(self, query: str, limit: int = 3) -> list[dict]:
        """Return up to ``limit`` products of a text query."""
        ...

    def cart_link(self, products: Sequence[dict]) -> str:
        """Create a shareable cart link from ``[{"id": int, "q": float}, ...]``."""
        ...
