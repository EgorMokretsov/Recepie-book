"""Cart of the missing ingredients of a recipe in Vkusvill (sprint 5, task 5).

The flow: take the recipe, drop the ingredients the fridge already covers, find each
remaining product through the MCP server and create one shareable cart link.  Nothing is
ordered — the user gets a link to their own cart and decides himself.

Quantities: an ingredient whose ``quantity_value`` is a mass or a volume is scaled by the
chosen servings and divided by the package size from the product name ("Молоко 900 мл");
when either number is unknown the product is added once.  The package count is a best
effort, not a promise: the search answer has no structured package data.
"""

from __future__ import annotations

import html
import logging
import math
import re
from typing import Sequence

from ..config import Settings
from ..db import Database
from ..errors import BadGateway, NotFound, ServiceUnavailable
from ..ml.preprocessing import lemmatize_terms
from ..models import fridge as fridge_model
from ..models import recipes as recipes_model
from ..ports import CatalogError, ProductCatalog
from ..validation import optional_int_in_range, require_positive_int
from .missing_ingredients import fridge_lemmas

logger = logging.getLogger(__name__)

# One search request per ingredient; the service allows 60 requests per minute, so a
# recipe with dozens of missing products would burn the limit on a single click.
MAX_CART_INGREDIENTS = 10
MAX_CART_SERVINGS = 100
PACKAGE_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?)\s*(кг|г|мл|л)\b", re.IGNORECASE)
UNIT_TO_GRAMS = {"г": 1.0, "кг": 1000.0, "мл": 1.0, "л": 1000.0}


def build_cart(
    db: Database,
    user_id: int,
    payload: dict,
    settings: Settings,
    *,
    catalog: ProductCatalog,
) -> dict:
    """Return the cart link and the matched/unmatched ingredients.

    The service depends on the :class:`ProductCatalog` port only; the concrete adapter
    (Vkusvill MCP) is chosen by the composition root, ``app/api/cart.py``.
    """
    if not settings.vkusvill_enabled:
        raise ServiceUnavailable("Integration with Vkusvill is disabled")

    recipe_id = require_positive_int(payload, "recipe_id")
    servings = optional_int_in_range(payload, "servings", minimum=1, maximum=MAX_CART_SERVINGS)
    recipe = recipes_model.get_recipe(db, recipe_id)
    if recipe is None:
        raise NotFound(f"Recipe {recipe_id} not found")

    factor = _servings_factor(recipe, servings)
    ingredients = recipes_model.list_ingredient_details(db, [recipe_id]).get(recipe_id, [])
    if not ingredients:
        ingredients = _fallback_ingredients(recipe)

    fridge = fridge_lemmas(
        [row["product_name"] for row in fridge_model.list_user_items(db, user_id)]
    )
    missing = [item for item in ingredients if not _covered(item["name"], fridge)]
    if not missing:
        return {
            "message": "All ingredients of the recipe are already in the fridge",
            "link": None,
            "matched": [],
            "unmatched": [],
        }

    matched: list[dict] = []
    unmatched: list[str] = []
    products: list[dict] = []
    for item in missing[:MAX_CART_INGREDIENTS]:
        try:
            found = catalog.search(str(item["name"]), limit=3)
        except CatalogError as exc:
            raise BadGateway("Vkusvill MCP did not answer the search") from exc
        product = _best_match(str(item["name"]), found)
        if product is None:
            unmatched.append(str(item["name"]))
            continue
        quantity = _packages(_needed_grams(item, factor), _package_grams(product))
        products.append({"id": product["id"], "q": quantity})
        matched.append(
            {
                "ingredient": str(item["name"]),
                "product_id": int(product["id"]),
                "product_name": _clean_text(product.get("name")),
                "price": _price(product),
                "url": product.get("url"),
                "quantity": quantity,
            }
        )

    for item in missing[MAX_CART_INGREDIENTS:]:
        unmatched.append(str(item["name"]))

    if not products:
        return {
            "message": "Vkusvill has no products for the missing ingredients",
            "link": None,
            "matched": [],
            "unmatched": unmatched,
        }

    try:
        link = catalog.cart_link(products)
    except CatalogError as exc:
        raise BadGateway("Vkusvill MCP did not create the cart") from exc

    logger.info(
        "Vkusvill cart for user %s: %s product(s), %s unmatched, recipe %s",
        user_id,
        len(matched),
        len(unmatched),
        recipe_id,
    )
    return {
        "message": f"Cart with {len(matched)} product(s) is ready",
        "link": link,
        "matched": matched,
        "unmatched": unmatched,
    }


def _servings_factor(recipe: dict, servings: int | None) -> float:
    """Scale factor of the chosen servings relative to the recipe ones (1.0 by default)."""
    base = recipe.get("servings")
    if servings is None or not isinstance(base, int) or base <= 0:
        return 1.0
    return servings / base


def _fallback_ingredients(recipe: dict) -> list[dict]:
    """Split the flat ingredient text of a manual recipe into pseudo rows."""
    names = [part.strip() for part in str(recipe.get("ingredients") or "").split(",")]
    return [
        {"name": name, "quantity": None, "quantity_value": None, "quantity_unit": None}
        for name in names
        if name
    ]


def _covered(name: str, fridge: set[str]) -> bool:
    """True when the fridge covers the ingredient (lemma intersection)."""
    lemmas = set(lemmatize_terms([name]))
    return bool(lemmas) and bool(lemmas & fridge)


def _clean_text(value: object) -> str:
    """Decode the HTML entities of the MCP answer ("Молоко 900&nbsp;мл")."""
    return " ".join(html.unescape(str(value or "")).split())


def _best_match(ingredient: str, products: Sequence[dict]) -> dict | None:
    """Pick the product whose name shares the most lemmas with the ingredient."""
    wanted = set(lemmatize_terms([ingredient]))
    if not wanted:
        return None
    best: tuple[float, dict] | None = None
    for product in products:
        name = _clean_text(product.get("name"))
        if not product.get("id") or not name:
            continue
        found = set(lemmatize_terms([name]))
        score = len(wanted & found) / len(wanted)
        if score <= 0:
            continue
        if best is None or score > best[0]:
            best = (score, product)
    return best[1] if best else None


def _package_grams(product: dict) -> float | None:
    """Package size in grams/millilitres parsed from the product text, if present."""
    for key in ("name", "unit", "weight"):
        text = _clean_text(product.get(key))
        for match in PACKAGE_PATTERN.finditer(text):
            value = float(match.group(1).replace(",", "."))
            unit = match.group(2).lower()
            if unit in ("кг", "л"):
                value *= 1000
            if value > 0:
                return value
    return None


def _needed_grams(item: dict, factor: float) -> float | None:
    """Mass/volume of the ingredient scaled to the chosen servings, in grams or ml."""
    value = item.get("quantity_value")
    unit = str(item.get("quantity_unit") or "").lower()
    if value is None or unit not in UNIT_TO_GRAMS:
        return None
    return float(value) * UNIT_TO_GRAMS[unit] * factor


def _packages(needed: float | None, package: float | None) -> float:
    """How many packages to add: ceil(needed / package), at least 1 and at most 40."""
    if not needed or not package:
        return 1.0
    return float(min(40, max(1, math.ceil(needed / package))))


def _price(product: dict) -> float | None:
    """Current price of the product: the MCP answer nests it as ``price.current``."""
    price = product.get("price")
    if isinstance(price, dict):
        current = price.get("current")
        return float(current) if isinstance(current, (int, float)) else None
    return float(price) if isinstance(price, (int, float)) else None
