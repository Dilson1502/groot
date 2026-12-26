#!/bin/bash
#
# Replaces the data of the production database with the local ones.
# Runs in the container of the compose service production-load.

set -euo pipefail

#######################################
# Runs SQL in the production database, over an encrypted connection.
# Globals:
#   PRODUCTION_DATABASE_URL
#   PRODUCTION_SSLMODE: "require" unless the target is a test database.
# Arguments:
#   Options of psql.
# Outputs:
#   Writes the rows to stdout.
# Returns:
#   0 when every statement works, non-zero on error.
#######################################
production() {
  PGSSLMODE="${PRODUCTION_SSLMODE}" PGCONNECT_TIMEOUT=10 \
    psql "${PRODUCTION_DATABASE_URL}" --no-psqlrc --quiet --tuples-only \
    --no-align --set ON_ERROR_STOP=1 "$@"
}

#######################################
# Runs one query in the local database.
# Globals:
#   DATABASE_URL
# Arguments:
#   The query.
# Outputs:
#   Writes the rows to stdout.
# Returns:
#   0 when the query works, non-zero on error.
#######################################
local_query() {
  psql "${DATABASE_URL}" --no-psqlrc --quiet --tuples-only --no-align \
    --set ON_ERROR_STOP=1 --command "$1"
}

#######################################
# Writes a message to stderr and ends the script.
# Arguments:
#   The message.
# Outputs:
#   Writes the message to stderr.
# Returns:
#   Never returns: exits with 1.
#######################################
fail() {
  echo "$1" >&2
  exit 1
}

#######################################
# Checks both databases, copies the rows and shows the result.
# Globals:
#   DATABASE_URL, PRODUCTION_DATABASE_URL
# Outputs:
#   Writes the publication that production has at the end.
# Returns:
#   0 when production has the local data, non-zero on error.
#######################################
main() {
  if [[ -z "${PRODUCTION_DATABASE_URL}" ]]; then
    # Hidden, and out of the history of the shell.
    read -rsp "Address of the production database: " PRODUCTION_DATABASE_URL
    echo
  fi

  local version_query="SELECT version_num FROM alembic_version"
  local source_version target_version
  source_version="$(local_query "${version_query}")"
  target_version="$(production --command "${version_query}")" ||
    fail "Cannot read the version of the production tables. Check the address,
and that a release has applied the migrations."
  [[ "${source_version}" == "${target_version}" ]] ||
    fail "The tables differ: local ${source_version}, production \
${target_version}. Apply the pending migrations first."
  [[ "$(local_query "SELECT count(*) FROM serving.publication")" == 1 ]] ||
    fail "The local database has no data. Run the pipeline first."

  # Locking the publication first makes the readers wait their turn.
  local tables
  tables="$(local_query "
    SELECT string_agg(format('serving.%I', tablename), ', '
      ORDER BY tablename <> 'publication', tablename)
    FROM pg_tables WHERE schemaname = 'serving'")"

  # A complete file: a dump cut in the middle must not reach production.
  local dump
  dump="$(mktemp)"
  pg_dump "${DATABASE_URL}" --data-only --schema=serving --no-owner \
    --file="${dump}"
  production --single-transaction --output /dev/null \
    --command "TRUNCATE ${tables}" --file "${dump}"
  rm "${dump}"

  echo "Production has the data published at $(production --command \
    "SELECT published_at FROM serving.publication")"
}

main "$@"
