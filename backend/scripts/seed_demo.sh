#!/usr/bin/env bash
# Import a demo catalogue into the database.
#
#   scripts/seed_demo.sh [DATASET] [LIMIT]
#
# Without arguments it uses data/povarenok when it exists, otherwise the 12-recipe
# sample from tests/data. LIMIT defaults to 2000; the sample is always imported whole.
# Set BUILD_MODEL=1 to build the TF-IDF artifact after the import.
set -euo pipefail

cd "$(dirname "$0")/.."

# A local checkout usually keeps the DSN in the root .env; Docker passes it directly.
if [[ -z "${DATABASE_URL:-}" && -f ../.env ]]; then
  set -a
  # shellcheck disable=SC1091
  . ../.env
  set +a
fi

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is not set; export it or add it to the root .env" >&2
  exit 2
fi

limit="${2:-${LIMIT:-2000}}"
dataset="${1:-}"

if [[ -z "$dataset" ]]; then
  if [[ -d data/povarenok ]]; then
    dataset="data/povarenok"
  elif [[ -f tests/data/povarenok_sample.json ]]; then
    dataset="tests/data/povarenok_sample.json"
    limit=12
    echo "data/povarenok not found; importing the 12-recipe test sample" >&2
  else
    echo "Dataset not found. Put it in data/povarenok, pass a path, or download it:" >&2
    echo "  python -m app.importer --download --destination data/povarenok" >&2
    exit 2
  fi
fi

echo "Importing $dataset (limit: $limit)"
python -m app.migrate
python -m app.importer --dataset "$dataset" --limit "$limit" --batch-size 1000

if [[ "${ENRICH:-0}" != "0" ]]; then
  echo "Enriching $ENRICH recipe(s) from the source pages"
  if ! python -m app.importer --enrich --limit "$ENRICH" --delay "${ENRICH_DELAY:-0.5}"; then
    echo "Enrichment failed; the catalogue is imported without steps and photos" >&2
  fi
fi

python - <<'PY'
from app.config import Settings
from app.db import Database

settings = Settings.from_env()
db = Database(settings.database_url, pool_min=1, pool_max=2)
try:
    row = db.fetch_one("SELECT count(*) AS total FROM recipes")
    total = int(row["total"]) if row else 0
    latest = db.fetch_all("SELECT recipe_name FROM recipes ORDER BY id DESC LIMIT 3")
finally:
    db.reset_pool()

print(f"Recipes in the database: {total}")
if latest:
    print("Latest: " + ", ".join(str(item["recipe_name"]) for item in latest))
PY

if [[ "${BUILD_MODEL:-0}" == "1" ]]; then
  bash scripts/build_model.sh
else
  echo "Next for smart recommendations: bash scripts/build_model.sh"
fi
