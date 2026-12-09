"""Recipe CRUD business logic."""

from __future__ import annotations

from ..db import Database
from ..errors import NotFound
from ..models import recipes as recipes_model
from .recipe_presenter import present_recipe, present_recipes
from .recipe_validation import validate_recipe_payload


def list_recipes(db: Database, *, limit: int, offset: int, search: str | None = None) -> list[dict]:
    """Return one page of recipes (openapi.yaml: ``?limit=&offset=&search=``).

    ``search`` matches the recipe name and the ingredient text; an empty value keeps the
    plain catalogue page, so the old clients of ``GET /recipes`` are unaffected.
    """
    if search:
        rows = recipes_model.search_recipes(db, query=search, limit=limit, offset=offset)
    else:
        rows = recipes_model.list_recipes(db, limit=limit, offset=offset)
    return present_recipes(db, rows)


def get_recipe(db: Database, recipe_id: int) -> dict:
    """Return one recipe or raise 404."""
    row = recipes_model.get_recipe(db, recipe_id)
    if row is None:
        raise NotFound(f"Recipe {recipe_id} not found")
    return present_recipe(db, row)


def create_recipe(db: Database, payload: dict) -> dict:
    """Create a recipe and return the ``/recipes`` POST response body."""
    recipe_id = recipes_model.create_recipe(db, validate_recipe_payload(payload))
    return {"message": f"Recipe {recipe_id} added successfully"}


def update_recipe(db: Database, recipe_id: int, payload: dict) -> dict:
    """Overwrite a recipe or raise 404."""
    if not recipes_model.update_recipe(db, recipe_id, validate_recipe_payload(payload)):
        raise NotFound(f"Recipe {recipe_id} not found")
    return {"message": f"Recipe {recipe_id} updated successfully"}


def delete_recipe(db: Database, recipe_id: int) -> dict:
    """Delete a recipe or raise 404."""
    if not recipes_model.delete_recipe(db, recipe_id):
        raise NotFound(f"Recipe {recipe_id} not found")
    return {"message": f"Recipe {recipe_id} deleted successfully"}
