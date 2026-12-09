-- 0007: ratings of a recipe (sprint 5, task 1).
--
-- One decision per user and recipe: "like" or "dislike".  The unique constraint makes
-- PUT /recipes/{id}/rating idempotent (a repeated call updates the value), and the
-- index serves the two reads of the recommendation module: the likes and the dislikes
-- of one user.

CREATE TABLE IF NOT EXISTS recipe_ratings (
    id         serial      PRIMARY KEY,
    user_id    integer     NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    recipe_id  integer     NOT NULL REFERENCES recipes (id) ON DELETE CASCADE,
    value      varchar(8)  NOT NULL CHECK (value IN ('like', 'dislike')),
    created_at timestamp   NOT NULL DEFAULT current_timestamp,
    CONSTRAINT recipe_ratings_user_recipe_key UNIQUE (user_id, recipe_id)
);

CREATE INDEX IF NOT EXISTS recipe_ratings_user_value_idx
    ON recipe_ratings (user_id, value);
