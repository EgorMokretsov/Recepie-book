"""Facade of the user preference profile (practice 6, variant 7).

The ``GET /profile/preferences`` endpoint used to assemble its answer from three modules
at once: the user row, the ratings of the user and the allergy preferences, with a text
fallback for profiles written outside ``/user_preferences``.  The API layer knew all of
that, and the fallback rule was easy to break in a second place.

:class:`ProfileFacade` hides the subsystem behind one method.  The endpoint asks for the
profile and receives a ready response body; the modules and the fallback stay inside.
"""

from __future__ import annotations

from ..db import Database
from ..errors import Unauthorized
from ..models import ratings as ratings_model
from ..models import users as users_model
from ..serializers import iso_datetime
from ..validation import parse_terms


class ProfileFacade:
    """One entry point to the preference profile of a user."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def preferences(self, user_id: int) -> dict:
        """Return ratings, their totals and the allergies of ``user_id``.

        The normalized ``user_allergy_preferences`` table is the source of truth; the
        text column of ``users`` stays a fallback for rows written outside
        ``/user_preferences`` (the same rule as the recommendation service).
        """
        user = users_model.get_user_by_id(self._db, user_id)
        if user is None:
            raise Unauthorized("User from the token does not exist")

        rows = ratings_model.list_rated_recipes(self._db, user_id)
        totals = ratings_model.counts(self._db, user_id)
        allergies = users_model.list_user_allergies(self._db, user_id) or parse_terms(
            user["allergies"]
        )
        return {
            "liked": totals["like"],
            "disliked": totals["dislike"],
            "allergies": allergies,
            "preferences": parse_terms(user["preferences"]),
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


def preferences(db: Database, user_id: int) -> dict:
    """Shortcut for :meth:`ProfileFacade.preferences` used by the API layer."""
    return ProfileFacade(db).preferences(user_id)
