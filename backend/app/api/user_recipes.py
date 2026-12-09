"""Own recipes: ``/profile/recipes`` (sprint 5, task 6).

All four routes are personal: the owner comes from the token, so the body and the URL
cannot choose another user (CONTRIBUTION.md §3).  A recipe created here appears in the
shared catalogue (``GET /recipes``, search, favourites) but only its author can change or
delete it.
"""

from __future__ import annotations

from flask import Blueprint, jsonify

from ..context import get_db
from ..security import current_user_id, token_required
from ..services import user_recipe_service
from ..validation import (
    DEFAULT_PAGE_LIMIT,
    MAX_PAGE_LIMIT,
    MAX_PAGE_OFFSET,
    json_object_body,
    query_int,
)

bp = Blueprint("user_recipes", __name__)


@bp.get("/profile/recipes")
@token_required
def list_own_recipes() -> tuple:
    """Return a page of the recipes of the token owner, newest first."""
    limit = query_int("limit", default=DEFAULT_PAGE_LIMIT, minimum=1, maximum=MAX_PAGE_LIMIT)
    offset = query_int("offset", default=0, minimum=0, maximum=MAX_PAGE_OFFSET)
    return (
        jsonify(
            user_recipe_service.list_recipes(
                get_db(), current_user_id(), limit=limit, offset=offset
            )
        ),
        200,
    )


@bp.post("/profile/recipes")
@token_required
def create_own_recipe() -> tuple:
    """Create a recipe owned by the token owner (ingredients in grams)."""
    payload = json_object_body()
    return jsonify(user_recipe_service.create_recipe(get_db(), current_user_id(), payload)), 201


@bp.put("/profile/recipes/<int:recipe_id>")
@token_required
def update_own_recipe(recipe_id: int) -> tuple:
    """Replace an owned recipe or return 404 for a foreign one."""
    payload = json_object_body()
    return (
        jsonify(user_recipe_service.update_recipe(get_db(), current_user_id(), recipe_id, payload)),
        200,
    )


@bp.delete("/profile/recipes/<int:recipe_id>")
@token_required
def delete_own_recipe(recipe_id: int) -> tuple:
    """Delete an owned recipe or return 404."""
    return jsonify(user_recipe_service.delete_recipe(get_db(), current_user_id(), recipe_id)), 200
