#!/usr/bin/env bash
# Build and check the TF-IDF artifact used by the smart recommendation mode.
#
# The artifact is deliberately not committed: it is derived from the Povarenok dataset,
# whose licence is not stated. Run this script after the dataset is imported.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is not set; import the dataset and export DATABASE_URL first" >&2
  exit 2
fi

out="${1:-app/ml/artifacts/v1.json}"
python -m app.ml.model --from-db --out "$out"
python -m app.ml.evaluate --model "$out"
echo "Artifact is ready: backend/$out"
