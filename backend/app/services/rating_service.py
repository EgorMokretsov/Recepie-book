"""Recipe ratings and the preference profile (sprint 5, task 1).

The owner always comes from the token: the body can only choose the value and the URL
only the recipe, so one user cannot rate or read the ratings of another
(CONTRIBUTION.md §3).  A rating is a small, explicit decision — "like" or "dislike" —
that both the profile screen and the baseline recommendation ranking read.
"""

from __future__ import annotations

from ..db import Database
from ..errors import NotFound, Unauthorized
from ..models import ratings as ratings_model
from ..models import recipes as recipes_model
from ..models import users as users_model
from ..serializers import iso_datetime
from ..validation import parse_terms, require_choice

LIKE = "like"
DISLIKE = "dislike"
RATING_VALUES = (LIKE, DISLIKE)


def rate_recipe(db: Database, user_id: int, recipe_id: int, payload: dict) -> dict:
    """Store the decision of the token owner about a recipe (idempotent).

    A repeated request with the same value is not an error: the row is updated and the
    answer stays 200, because the resource (one decision about one recipe) exists after
    both calls.
    """
    value = require_choice(payload, "value", RATING_VALUES)
    if recipes_model.get_recipe(db, recipe_id) is None:
        raise NotFound(f"Recipe {recipe_id} not found")
    row = ratings_model.upsert_rating(db, user_id, recipe_id, value)
    return {
        "message": f"Recipe {recipe_id} rated as {value}",
        "recipe_id": recipe_id,
        "value": value,
        "created_at": iso_datetime(row["created_at"]),
    }


def remove_rating(db: Database, user_id: int, recipe_id: int) -> dict:
    """Remove the decision of the token owner or return 404.

    A rating of another user is invisible here, so a missing row is reported as 404
    instead of 403: the answer does not disclose whether the row exists.
    """
    if not ratings_model.remove_rating(db, user_id, recipe_id):
        raise NotFound(f"Recipe {recipe_id} has no rating of this user")
    return {"message": f"Rating of recipe {recipe_id} removed"}


def get_rating(db: Database, user_id: int, recipe_id: int) -> dict:
    """Return the current decision of the token owner (``value`` is ``null`` if none)."""
    if recipes_model.get_recipe(db, recipe_id) is None:
        raise NotFound(f"Recipe {recipe_id} not found")
    return {"recipe_id": recipe_id, "value": ratings_model.get_rating(db, user_id, recipe_id)}


def preferences(db: Database, user_id: int) -> dict:
    """Return the preference profile: ratings, their totals and the allergies.

    The normalized ``user_allergy_preferences`` table is the source of truth; the text
    column of ``users`` stays a fallback for rows written outside ``/user_preferences``
    (the same rule as the recommendation service).
    """
    user = users_model.get_user_by_id(db, user_id)
    if user is None:
        raise Unauthorized("User from the token does not exist")

    rows = ratings_model.list_rated_recipes(db, user_id)
    totals = ratings_model.counts(db, user_id)
    allergies = users_model.list_user_allergies(db, user_id) or parse_terms(user["allergies"])
    return {
        "liked": totals[LIKE],
        "disliked": totals[DISLIKE],
        "allergies": allergies,
        "ratings": [
            {
                "recipe_id": int(row["recipe_id"]),
                "recipe_name": row["recipe_name"],
                "value": row["value"],
                "created_at": iso_datetime(row["created_at"]),
            }
            for row in rows
        ],
    }
