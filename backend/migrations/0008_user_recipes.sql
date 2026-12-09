-- 0008: user recipes (sprint 5, task 6).
--
-- A recipe created through POST /profile/recipes belongs to its author; imported and
-- legacy manual recipes have owner_id = NULL and stay the shared catalogue.  The index
-- serves GET /profile/recipes (own list) and the ownership checks of PUT/DELETE.

ALTER TABLE recipes
    ADD COLUMN IF NOT EXISTS owner_id integer REFERENCES users (id) ON DELETE CASCADE;

CREATE INDEX IF NOT EXISTS recipes_owner_idx ON recipes (owner_id);
