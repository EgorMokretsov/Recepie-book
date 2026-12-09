"""SQL access layer for the ``recipe_ratings`` table (parameterised queries only).

One row per pair ``(user_id, recipe_id)``: the unique constraint
``recipe_ratings_user_recipe_key`` turns a repeated rating into an update, so the API
stays idempotent (sprint 5, task 1).
"""

from __future__ import annotations

from ..db import Database

RATING_VALUES = ("like", "dislike")

UPSERT_SQL = """
    INSERT INTO recipe_ratings (user_id, recipe_id, value)
    VALUES (%s, %s, %s)
    ON CONFLICT ON CONSTRAINT recipe_ratings_user_recipe_key
    DO UPDATE SET value = EXCLUDED.value, created_at = current_timestamp
    RETURNING recipe_id, value, created_at
"""

# The preference profile answers with the recipe name, so the ratings are joined with
# the recipes table.  Order: the newest decision first, the id is the tiebreaker because
# current_timestamp is the start of the transaction (same rule as favorites).
RATED_RECIPES_SQL = """
    SELECT r.recipe_id, r.value, r.created_at, recipes.recipe_name
    FROM recipe_ratings AS r
    JOIN recipes ON recipes.id = r.recipe_id
    WHERE r.user_id = %s
    ORDER BY r.created_at DESC, r.recipe_id DESC
"""


def upsert_rating(db: Database, user_id: int, recipe_id: int, value: str) -> dict:
    """Store the decision of ``user_id`` about ``recipe_id`` and return the row."""
    row = db.fetch_one(UPSERT_SQL, (user_id, recipe_id, value))
    assert row is not None  # RETURNING of an INSERT ... ON CONFLICT always yields a row
    return row


def remove_rating(db: Database, user_id: int, recipe_id: int) -> bool:
    """Delete the decision; ``False`` when the user has not rated the recipe."""
    sql = "DELETE FROM recipe_ratings WHERE user_id = %s AND recipe_id = %s"
    return db.execute(sql, (user_id, recipe_id)) > 0


def get_rating(db: Database, user_id: int, recipe_id: int) -> str | None:
    """Return ``"like"``/``"dislike"`` or ``None`` when the recipe is not rated."""
    sql = "SELECT value FROM recipe_ratings WHERE user_id = %s AND recipe_id = %s"
    row = db.fetch_one(sql, (user_id, recipe_id))
    return str(row["value"]) if row is not None else None


def list_rated_recipes(db: Database, user_id: int) -> list[dict]:
    """Return every rating of ``user_id`` with the recipe name, newest first."""
    return db.fetch_all(RATED_RECIPES_SQL, (user_id,))


def ids_by_value(db: Database, user_id: int, value: str) -> list[int]:
    """Return the recipe ids rated as ``value`` by ``user_id``.

    Used by the recommendation module: liked recipes get a bonus, disliked ones are
    excluded from the answer.
    """
    sql = """
        SELECT recipe_id
        FROM recipe_ratings
        WHERE user_id = %s AND value = %s
        ORDER BY recipe_id
    """
    return [int(row["recipe_id"]) for row in db.fetch_all(sql, (user_id, value))]


def counts(db: Database, user_id: int) -> dict[str, int]:
    """Return ``{"like": n, "dislike": m}`` for one user (zeros when nothing is rated)."""
    sql = """
        SELECT value, count(*) AS total
        FROM recipe_ratings
        WHERE user_id = %s
        GROUP BY value
    """
    totals = {str(row["value"]): int(row["total"]) for row in db.fetch_all(sql, (user_id,))}
    return {value: totals.get(value, 0) for value in RATING_VALUES}
