#!/bin/bash
#
# Build every image and check that the parts work together, with a temporary
# database and invented data. It has its own compose project and ports, so it
# does not touch the app or the data of docker compose up.
#   bash scripts/test_app.sh

set -euo pipefail

export APP_PORT="${APP_PORT:-8090}"
export BACKEND_PORT="${BACKEND_PORT:-8091}"
export ADMINER_PORT="${ADMINER_PORT:-8092}"
readonly SITE="http://127.0.0.1:${APP_PORT}"
readonly COMPOSE=(docker compose --project-name groot-app-test)

#######################################
# Delete the containers and the temporary database.
# Globals:
#   COMPOSE
# Outputs:
#   Writes the messages of the app to stderr when a check failed.
# Returns:
#   The status that the script had.
#######################################
clean_up() {
  local status="$?"
  if ((status)); then
    "${COMPOSE[@]}" logs >&2
  fi
  "${COMPOSE[@]}" --profile production down --volumes
  return "${status}"
}

#######################################
# Run SQL in the temporary Postgres.
# Globals:
#   COMPOSE
# Arguments:
#   Name of the database, and options of psql.
# Outputs:
#   Writes the rows to stdout.
# Returns:
#   0 when every statement works, non-zero on error.
#######################################
run_sql() {
  local database="$1"
  shift
  "${COMPOSE[@]}" exec -T postgres psql --username yields \
    --dbname "${database}" --quiet --tuples-only --no-align \
    --set ON_ERROR_STOP=1 "$@"
}

#######################################
# Copy the data to a second database, as if it were production.
# Globals:
#   COMPOSE
# Returns:
#   0 when the copy has the data, non-zero otherwise.
#######################################
test_production_load() {
  local -x PRODUCTION_SSLMODE=disable
  local -x PRODUCTION_DATABASE_URL="postgresql://yields:${POSTGRES_PASSWORD:-local}@postgres:5432/production"
  run_sql yields --command "CREATE DATABASE production"
  "${COMPOSE[@]}" run --rm --no-deps \
    -e DATABASE_URL="${PRODUCTION_DATABASE_URL}" migrations
  # Load twice: the second one must replace the rows of the first.
  "${COMPOSE[@]}" run --rm --no-deps production-load
  "${COMPOSE[@]}" run --rm --no-deps production-load
  [[ "$(run_sql production --command \
    "SELECT count(*) FROM serving.municipalities")" == 1 ]]
}

#######################################
# Build, migrate, test and open the app.
# Globals:
#   ADMINER_PORT, BACKEND_PORT, COMPOSE, SITE
# Outputs:
#   Writes the progress to stdout.
# Returns:
#   0 when everything works, non-zero otherwise.
#######################################
main() {
  trap clean_up EXIT
  "${COMPOSE[@]}" build migrations data backend frontend
  "${COMPOSE[@]}" up --detach --wait postgres

  echo "Migrations"
  "${COMPOSE[@]}" run --rm --no-deps migrations
  "${COMPOSE[@]}" run --rm --no-deps migrations pytest -q tests

  echo "Tests that need the database"
  run_sql yields <scripts/sample_data.sql
  "${COMPOSE[@]}" run --rm --no-deps data pytest -q tests/test_database.py
  # Skip the other test of this file, which needs the real data.
  "${COMPOSE[@]}" run --rm --no-deps backend \
    pytest -q tests/test_postgres.py -k "not reads_everything"
  test_production_load

  echo "The whole app"
  "${COMPOSE[@]}" up --detach --wait --no-deps backend
  "${COMPOSE[@]}" up --detach --wait --no-deps frontend
  local page municipalities
  page="$(curl --fail --silent --show-error "${SITE}/")"
  [[ "${page}" == *"<title"* ]]
  municipalities="$(curl --fail --silent --show-error \
    "${SITE}/api/v1/municipalities")"
  [[ "${municipalities}" == *05001* ]]

  echo "The other local ports"
  "${COMPOSE[@]}" up --detach --no-deps adminer
  curl --fail --silent --show-error --output /dev/null --retry 10 \
    --retry-delay 1 --retry-all-errors \
    "http://127.0.0.1:${BACKEND_PORT}/api/v1/health" \
    "http://127.0.0.1:${ADMINER_PORT}/" --output /dev/null

  local assessment logs
  assessment="$(curl --fail --silent --show-error \
    --header "Content-Type: application/json" \
    --data '{"lat": 6.2345, "lon": -75.5432, "crop": "coffee",
      "municipality": "05001"}' \
    "${SITE}/api/v1/assessment")"
  [[ "${assessment}" == *'"status"'* ]]
  logs="$("${COMPOSE[@]}" logs backend frontend 2>&1)"
  if [[ "${logs}" == *75.5432* ]]; then
    echo "The coordinates are in the logs" >&2
    return 1
  fi

  # Give the backend another address, as a deployment does: the page must find
  # it.
  "${COMPOSE[@]}" up --detach --wait --no-deps --force-recreate backend
  curl --fail --silent --show-error --output /dev/null --retry 10 \
    --retry-delay 3 --retry-all-errors "${SITE}/api/v1/health"
  echo "The app works"
}

main "$@"
