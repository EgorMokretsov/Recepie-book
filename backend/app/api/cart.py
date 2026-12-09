"""Vkusvill cart endpoint: ``POST /cart_link`` (sprint 5, task 5).

The integration is opt-in: ``VKUSVILL_MCP_ENABLED`` defaults to off, so a fresh
installation and the CI never call the external service.  The owner comes from the token;
the body only names the recipe and, optionally, the chosen servings.
"""

from __future__ import annotations

from flask import Blueprint, jsonify

from ..context import get_db, get_settings
from ..security import current_user_id, token_required
from ..services import cart_service
from ..validation import json_object_body

bp = Blueprint("cart", __name__)


@bp.post("/cart_link")
@token_required
def cart_link() -> tuple:
    """Create a Vkusvill cart with the ingredients missing from the fridge."""
    payload = json_object_body()
    answer = cart_service.build_cart(get_db(), current_user_id(), payload, get_settings())
    return jsonify(answer), 200
