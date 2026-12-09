"""Missing ingredients of a recipe: what to buy for it (sprint 5, task 2).

The recommendation answer carries ``missing_ingredients`` per recipe: the screen shows
"докупить" without a second request and without repeating the matching rules of the
backend.  Matching goes by lemma, the same normalization the allergen filter and the ML
module use (``app.ml.preprocessing``), so "молоко" in the fridge covers "Молоко 3,2%"
in a recipe while "кокосовое молоко" stays a different product.

Manual recipes created through ``POST /recipes`` have no ``recipe_ingredients`` rows, so
the flat ``ingredients`` text ("milk, sugar, rice") is the fallback of this module.
"""

from __future__ import annotations

from typing import Sequence

from ..ml.preprocessing import lemmatize_terms


def fridge_lemmas(product_names: Sequence[str]) -> set[str]:
    """Lemmas of the products in the fridge, used for the coverage check."""
    return set(lemmatize_terms(product_names))


def missing_ingredients(recipe: dict, fridge: set[str]) -> list[str]:
    """Return the ingredient names of ``recipe`` that the fridge does not cover."""
    names = [str(item["name"]) for item in recipe.get("ingredient_list") or []]
    if not names:
        names = [part.strip() for part in str(recipe.get("ingredients") or "").split(",")]
        names = [name for name in names if name]
    missing: list[str] = []
    for name in names:
        lemmas = set(lemmatize_terms([name]))
        # An ingredient with no lemmas (punctuation only) is reported rather than
        # silently dropped: a missing product is a user-facing fact.
        if lemmas and lemmas & fridge:
            continue
        missing.append(name)
    return missing


def attach_missing_ingredients(recipes: list[dict], product_names: Sequence[str]) -> None:
    """Write ``missing_ingredients`` into every presented recipe (in place)."""
    fridge = fridge_lemmas(product_names)
    for recipe in recipes:
        recipe["missing_ingredients"] = missing_ingredients(recipe, fridge)
