#!/usr/bin/env bash
# One-command deployment for the Recepie Book stand.
#
#   ./deploy.sh [options]
#
# Options:
#   --limit N        recipes to import (default 2000)
#   --dataset PATH   dataset inside backend/ (default: data/povarenok, then sample)
#   --download       download the Povarenok dataset from Kaggle first
#   --enrich N       enrich N recipes with steps, time and photos
#   --model          build the TF-IDF artifact after the import
#   --vkusvill       enable the Vkusvill cart integration
#   --demo-user      create a demo account and print its credentials
#   --no-data        deploy without importing recipes
#   --no-build       use the existing images
#   --reset          remove containers and the database volume first (destructive)
#   -h, --help       show this help
set -euo pipefail

cd "$(dirname "$0")"

LIMIT=2000
DATASET=""
DOWNLOAD=0
ENRICH=0
MODEL=0
VKUSVILL=0
DEMO_USER=0
IMPORT_DATA=1
BUILD=1
RESET=0

usage() {
  sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --limit) LIMIT="${2:?--limit needs a number}"; shift 2 ;;
    --dataset) DATASET="${2:?--dataset needs a path}"; shift 2 ;;
    --download) DOWNLOAD=1; shift ;;
    --enrich) ENRICH="${2:?--enrich needs a number}"; shift 2 ;;
    --model) MODEL=1; shift ;;
    --vkusvill) VKUSVILL=1; shift ;;
    --demo-user) DEMO_USER=1; shift ;;
    --no-data) IMPORT_DATA=0; shift ;;
    --no-build) BUILD=0; shift ;;
    --reset) RESET=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is required" >&2
  exit 2
fi

if docker compose version >/dev/null 2>&1; then
  compose() { docker compose "$@"; }
elif command -v docker-compose >/dev/null 2>&1; then
  compose() { docker-compose "$@"; }
else
  echo "docker compose (or docker-compose) is required" >&2
  exit 2
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

set_env() {
  local key="$1" value="$2"
  if grep -q "^${key}=" .env; then
    sed -i "s|^${key}=.*|${key}=${value}|" .env
  else
    printf '%s=%s\n' "$key" "$value" >> .env
  fi
}

random_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c 'import secrets; print(secrets.token_hex(32))'
  else
    echo "openssl or python3 is required to generate JWT_SECRET" >&2
    exit 2
  fi
}

# The compose file requires a non-empty JWT_SECRET. Generate one once; keep existing values.
if ! grep -Eq '^JWT_SECRET=.+' .env; then
  set_env JWT_SECRET "$(random_secret)"
  echo "Generated JWT_SECRET in .env"
fi
if ! grep -Eq '^FLASK_SECRET_KEY=.+' .env; then
  set_env FLASK_SECRET_KEY "$(random_secret)"
fi
if ! grep -Eq '^VITE_API_URL=.+' .env; then
  set_env VITE_API_URL "http://localhost:${BACKEND_PORT:-8000}"
fi
if [[ "$VKUSVILL" == "1" ]]; then
  set_env VKUSVILL_MCP_ENABLED true
  echo "Vkusvill integration enabled in .env"
fi

if [[ "$RESET" == "1" ]]; then
  echo "Removing containers and the database volume..."
  compose down -v
fi

# Load the resulting settings for ports and the readiness check.
set -a
# shellcheck disable=SC1091
. ./.env
set +a

echo "Starting the stack..."
if [[ "$BUILD" == "1" ]]; then
  compose up -d --build
else
  compose up -d
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required for the readiness check" >&2
  exit 2
fi

ready=0
for _ in $(seq 1 60); do
  if curl -fsS "http://localhost:${BACKEND_PORT:-8000}/ready" >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 3
done

if [[ "$ready" != "1" ]]; then
  echo "Backend did not become ready; logs:" >&2
  compose logs --tail=80 backend db >&2
  exit 1
fi
echo "Backend is ready: http://localhost:${BACKEND_PORT:-8000}"

if [[ "$IMPORT_DATA" == "1" ]]; then
  if [[ "$DOWNLOAD" == "1" ]]; then
    if ! grep -Eq '^KAGGLE_USERNAME=.+' .env || ! grep -Eq '^KAGGLE_KEY=.+' .env; then
      echo "KAGGLE_USERNAME and KAGGLE_KEY must be set in .env for --download" >&2
      exit 2
    fi
    echo "Downloading the Povarenok dataset..."
    compose exec -T backend python -m app.importer \
      --download --destination data/povarenok \
      --limit "$LIMIT" --batch-size 1000
    DATASET="data/povarenok"
  fi

  echo "Importing recipes..."
  seed_args=()
  [[ -n "$DATASET" ]] && seed_args+=("$DATASET")
  compose exec -T \
    -e LIMIT="$LIMIT" \
    -e ENRICH="$ENRICH" \
    -e BUILD_MODEL="$MODEL" \
    backend bash scripts/seed_demo.sh "${seed_args[@]}"
fi

if [[ "$DEMO_USER" == "1" ]]; then
  demo_email="${DEMO_EMAIL:-demo@example.com}"
  demo_password="${DEMO_PASSWORD:-$(random_secret | cut -c1-16)}"
  register=$(curl -sS -o /tmp/recepie-register.json -w '%{http_code}' \
    -X POST "http://localhost:${BACKEND_PORT:-8000}/register" \
    -H 'Content-Type: application/json' \
    -d "{\"username\":\"demo\",\"email\":\"${demo_email}\",\"password\":\"${demo_password}\"}") || true
  if [[ "$register" != "201" && "$register" != "400" ]]; then
    echo "Could not create the demo user (HTTP $register)" >&2
    exit 1
  fi
  if [[ "$register" == "201" ]]; then
    echo "Demo user: ${demo_email} / ${demo_password}"
  else
    echo "Demo user ${demo_email} already exists; set DEMO_PASSWORD to its password if needed"
  fi
fi

echo
echo "Ready:"
echo "  frontend: http://localhost:${FRONTEND_PORT:-3000}"
echo "  API:      http://localhost:${BACKEND_PORT:-8000}"
echo "  Swagger:  http://localhost:${SWAGGER_PORT:-8080}"
