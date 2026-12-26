#!/bin/bash
#
# Replace the data of the production database with the local ones.
# Runs in the container of the compose service production-load.

set -euo pipefail

readonly CONNECT_TIMEOUT_S=10
readonly VERSION_QUERY="SELECT version_num FROM alembic_version"

#######################################
# Run SQL in the production database, over an encrypted connection.
# Globals:
#   CONNECT_TIMEOUT_S, PRODUCTION_DATABASE_URL
#   PRODUCTION_SSLMODE: "require" unless the target is a test database.
# Arguments:
#   Options of psql.
# Outputs:
#   Writes the rows to stdout.
# Returns:
#   0 when every statement works, non-zero on error.
#######################################
query_production() {
  PGSSLMODE="${PRODUCTION_SSLMODE}" PGCONNECT_TIMEOUT="${CONNECT_TIMEOUT_S}" \
    psql "${PRODUCTION_DATABASE_URL}" --no-psqlrc --quiet --tuples-only \
    --no-align --set ON_ERROR_STOP=1 "$@"
}

#######################################
# Run one query in the local database.
# Globals:
#   DATABASE_URL
# Arguments:
#   The query.
# Outputs:
#   Writes the rows to stdout.
# Returns:
#   0 when the query works, non-zero on error.
#######################################
query_local() {
  psql "${DATABASE_URL}" --no-psqlrc --quiet --tuples-only --no-align \
    --set ON_ERROR_STOP=1 --command "$1"
}

#######################################
# Write a message to stderr and end the script.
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
# Check both databases, copy the rows and show the result.
# Globals:
#   DATABASE_URL, PRODUCTION_DATABASE_URL, VERSION_QUERY
# Outputs:
#   Writes the publication that production has at the end.
# Returns:
#   0 when production has the local data, non-zero on error.
#######################################
main() {
  if [[ -z "${PRODUCTION_DATABASE_URL}" ]]; then
    # Keep the address hidden and out of the history of the shell.
    read -rsp "Address of the production database: " PRODUCTION_DATABASE_URL
    echo
  fi

  local source_version target_version
  source_version="$(query_local "${VERSION_QUERY}")"
  target_version="$(query_production --command "${VERSION_QUERY}")" ||
    fail "Cannot read the version of the production tables. Check the address,
and that a release has applied the migrations."
  [[ "${source_version}" == "${target_version}" ]] ||
    fail "The tables differ: local ${source_version}, production \
${target_version}. Apply the pending migrations first."
  [[ "$(query_local "SELECT count(*) FROM serving.publication")" == 1 ]] ||
    fail "The local database has no data. Run the pipeline first."

  # Lock the publication first, to make the readers wait their turn.
  local tables
  tables="$(query_local "
    SELECT string_agg(format('serving.%I', tablename), ', '
      ORDER BY tablename <> 'publication', tablename)
    FROM pg_tables WHERE schemaname = 'serving'")"

  # Write a complete file: a dump cut in the middle must not reach production.
  local dump
  dump="$(mktemp)"
  pg_dump "${DATABASE_URL}" --data-only --schema=serving --no-owner \
    --file="${dump}"
  query_production --single-transaction --output /dev/null \
    --command "TRUNCATE ${tables}" --file "${dump}"
  rm "${dump}"

  echo "Production has the data published at $(query_production --command \
    "SELECT published_at FROM serving.publication")"
}

main "$@"
