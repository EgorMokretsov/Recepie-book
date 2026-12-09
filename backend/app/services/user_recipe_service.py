"""Own recipes of a user (sprint 5, task 6).

A user recipe is a row of ``recipes`` with ``owner_id`` set and one
``recipe_ingredients`` row per ingredient, where the amount is stored in grams
(``quantity_value`` with the unit ``г``).  Imported and legacy manual recipes have
``owner_id = NULL``: they stay the shared catalogue and cannot be edited through
``/profile/recipes``.

The owner always comes from the token: a foreign recipe is reported as 404, so the answer
does not disclose that it exists (the same rule as favourites and ratings).
"""

from __future__ import annotations

from ..db import Database
from ..errors import BadRequest, NotFound
from ..models import recipes as recipes_model
from ..validation import (
    MAX_COOKING_TIME_MINUTES,
    MAX_DIFFICULTY_LENGTH,
    MAX_RECIPE_NAME_LENGTH,
    MAX_TEXT_FIELD_LENGTH,
    MIN_COOKING_TIME_MINUTES,
    optional_int_in_range,
    optional_string,
    require_string,
)
from .recipe_presenter import present_recipe, present_recipes

MAX_USER_INGREDIENTS = 50
MAX_INGREDIENT_NAME_LENGTH = 200  # recipe_ingredients.ingredient_name
MAX_GRAMS = 100_000.0
MAX_SERVINGS = 100


def create_recipe(db: Database, user_id: int, payload: dict) -> dict:
    """Create an owned recipe and return it in the shape of ``components.schemas.Recipe``."""
    data, ingredients = _validated(payload)
    recipe_id = recipes_model.create_user_recipe(db, user_id, data, ingredients)
    row = recipes_model.get_recipe(db, recipe_id)
    assert row is not None
    return present_recipe(db, row)


def update_recipe(db: Database, user_id: int, recipe_id: int, payload: dict) -> dict:
    """Replace an owned recipe; a foreign or unknown id is a 404."""
    data, ingredients = _validated(payload)
    if not recipes_model.update_user_recipe(db, recipe_id, user_id, data, ingredients):
        raise NotFound(f"Recipe {recipe_id} not found")
    row = recipes_model.get_recipe(db, recipe_id)
    assert row is not None
    return present_recipe(db, row)


def delete_recipe(db: Database, user_id: int, recipe_id: int) -> dict:
    """Delete an owned recipe or return 404."""
    if not recipes_model.delete_user_recipe(db, recipe_id, user_id):
        raise NotFound(f"Recipe {recipe_id} not found")
    return {"message": f"Recipe {recipe_id} deleted"}


def list_recipes(db: Database, user_id: int, *, limit: int, offset: int) -> list[dict]:
    """Return one page of own recipes, newest first."""
    rows = recipes_model.list_user_recipes(db, user_id, limit=limit, offset=offset)
    return present_recipes(db, rows)


def _validated(payload: dict) -> tuple[dict, list[dict]]:
    """Validate ``UserRecipeInput`` and build the recipe row plus ingredient rows."""
    name = require_string(payload, "name", max_length=MAX_RECIPE_NAME_LENGTH)
    raw = payload.get("ingredients")
    if not isinstance(raw, list) or not raw:
        raise BadRequest("Field 'ingredients' must be a non-empty array")
    if len(raw) > MAX_USER_INGREDIENTS:
        raise BadRequest(f"At most {MAX_USER_INGREDIENTS} ingredients are allowed")

    ingredients: list[dict] = []
    seen: set[str] = set()
    for position, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise BadRequest("Every ingredient must be an object")
        ingredient_name = require_string(item, "name", max_length=MAX_INGREDIENT_NAME_LENGTH)
        key = ingredient_name.lower()
        if key in seen:
            raise BadRequest(f"Ingredient '{ingredient_name}' is duplicated")
        seen.add(key)
        grams = _grams(item.get("grams"))
        ingredients.append(
            {
                "name": ingredient_name,
                "grams": grams,
                "quantity_text": f"{grams:g} г",
                "sort_order": position,
            }
        )

    data = {
        "name": name,
        # The flat text keeps the existing search, the ML module and the cart working:
        # user recipes have no importer that would build it for them.
        "ingredients": ", ".join(f"{item['name']} — {item['grams']:g} г" for item in ingredients),
        "instructions": optional_string(payload, "instructions", max_length=MAX_TEXT_FIELD_LENGTH),
        "difficulty_level": optional_string(
            payload, "difficulty_level", max_length=MAX_DIFFICULTY_LENGTH
        ),
        "cooking_time_minutes": optional_int_in_range(
            payload,
            "cooking_time_minutes",
            minimum=MIN_COOKING_TIME_MINUTES,
            maximum=MAX_COOKING_TIME_MINUTES,
        ),
        "servings": optional_int_in_range(payload, "servings", minimum=1, maximum=MAX_SERVINGS),
    }
    return data, ingredients


def _grams(value: object) -> float:
    """Validate the gram amount of one ingredient (positive, at most ``MAX_GRAMS``)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise BadRequest("Field 'grams' must be a number")
    grams = float(value)
    if grams <= 0 or grams > MAX_GRAMS:
        raise BadRequest(f"Field 'grams' must be between 0 and {MAX_GRAMS:g}")
    return round(grams, 3)
