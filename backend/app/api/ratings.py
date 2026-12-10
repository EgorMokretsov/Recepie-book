"""Rating endpoints: ``/recipes/{id}/rating`` and the preference profile.

The routes are personal: ``token_required`` takes the owner from the token, so neither
the URL nor the body can choose another user (CONTRIBUTION.md §3).
"""

from __future__ import annotations

from flask import Blueprint, jsonify

from ..context import get_db
from ..security import current_user_id, token_required
from ..services import profile_facade, rating_service, user_service
from ..validation import json_object_body

bp = Blueprint("ratings", __name__)


@bp.get("/recipes/<int:recipe_id>/rating")
@token_required
def get_rating(recipe_id: int) -> tuple:
    """Return the decision of the token owner about the recipe (``value`` may be null)."""
    return jsonify(rating_service.get_rating(get_db(), current_user_id(), recipe_id)), 200


@bp.put("/recipes/<int:recipe_id>/rating")
@token_required
def rate_recipe(recipe_id: int) -> tuple:
    """Like or dislike a recipe: ``{"value": "like" | "dislike"}`` (idempotent)."""
    payload = json_object_body()
    return jsonify(rating_service.rate_recipe(get_db(), current_user_id(), recipe_id, payload)), 200


@bp.delete("/recipes/<int:recipe_id>/rating")
@token_required
def remove_rating(recipe_id: int) -> tuple:
    """Remove the rating of the token owner or return 404."""
    return jsonify(rating_service.remove_rating(get_db(), current_user_id(), recipe_id)), 200


@bp.get("/profile/preferences")
@token_required
def preferences() -> tuple:
    """Return ratings, their totals and the allergies of the token owner.

    The endpoint delegates the whole subsystem to the profile facade (practice 6,
    variant 7), so the HTTP layer does not know about the user and rating models.
    """
    return jsonify(profile_facade.preferences(get_db(), current_user_id())), 200


@bp.put("/profile/preferences")
@token_required
def update_preferences() -> tuple:
    """Replace the allergies and preferences of the token owner."""
    payload = json_object_body()
    return jsonify(user_service.update_profile(get_db(), current_user_id(), payload)), 200
