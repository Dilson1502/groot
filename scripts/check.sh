#!/bin/bash
#
# Check the style, the types, the language and the tests of the repository.
# Runs in the container of scripts/Dockerfile:
#   docker compose run --rm checks        reports every problem.
#   docker compose run --rm checks fix    fixes the format first.

set -uo pipefail

readonly CONFIG="/repo/pyproject.toml"
readonly NODE_TOOLS="/repo/frontend/node_modules"
readonly SHELL_FILES=(data/run_pipeline.sh scripts/*.sh)
logs="$(mktemp -d)"
readonly logs
names=()
pids=()

#######################################
# Start one check without waiting for it.
# Globals:
#   logs, names, pids
# Arguments:
#   Name of the check, and the command with its arguments.
# Outputs:
#   Writes the messages of the command to a file in logs.
#######################################
check() {
  local name="$1"
  shift
  "$@" >"${logs}/${#names[@]}" 2>&1 &
  names+=("${name}")
  pids+=("$!")
}

#######################################
# Wait for every check, so that one failure does not hide the others.
# Globals:
#   logs, names, pids
# Outputs:
#   Writes the name, the result and, if it fails, the messages to stdout.
# Returns:
#   0 when everything is right, 1 otherwise.
#######################################
report() {
  local failures=0
  local i
  for i in "${!names[@]}"; do
    if wait "${pids[i]}"; then
      echo "ok      ${names[i]}"
    else
      failures=$((failures + 1))
      echo "FAILED  ${names[i]}"
      cat "${logs}/${i}"
    fi
  done
  if ((failures)); then
    echo "${failures} checks failed"
    return 1
  fi
  echo "Everything is right"
}

#######################################
# Run a command in a folder.
# Arguments:
#   Folder, and the command with its arguments.
# Returns:
#   The status of the command.
#######################################
run_in_folder() {
  local folder="$1"
  shift
  (cd "${folder}" && PYTHONPATH="${PWD}" "$@")
}

#######################################
# Fix what the tools can fix on their own.
# Globals:
#   NODE_TOOLS, SHELL_FILES
#######################################
fix() {
  ruff check --quiet --fix .
  ruff format .
  shfmt -i 2 -ci -w "${SHELL_FILES[@]}"
  run_in_folder frontend node "${NODE_TOOLS}/eslint/bin/eslint.js" --fix .
  run_in_folder frontend node "${NODE_TOOLS}/prettier/bin/prettier.cjs" \
    --log-level warn --write .
}

#######################################
# Run every check at the same time.
# Globals:
#   CONFIG, NODE_TOOLS, SHELL_FILES
# Arguments:
#   "fix" to fix the format first.
# Returns:
#   0 when everything is right, 1 otherwise.
#######################################
main() {
  if [[ "${1:-}" == "fix" ]]; then
    fix
  fi
  check "language" python scripts/check_language.py
  check "article" python scripts/check_article.py
  check "Python format" ruff format --check .
  check "Python style" ruff check .
  check "wording" python scripts/check_wording.py
  check "Python docstrings" \
    python scripts/check_docstrings.py data/src data/tests backend database scripts
  local part
  for part in data backend; do
    check "Python types: ${part}" run_in_folder "${part}" \
      mypy --config-file "${CONFIG}" --cache-dir "/tmp/mypy/${part}" src tests
  done
  check "Python types: database" run_in_folder database \
    mypy --config-file "${CONFIG}" --cache-dir /tmp/mypy/database \
    migrations tests
  check "Python types: scripts" \
    mypy --cache-dir /tmp/mypy/scripts scripts/*.py
  check "shell format" shfmt -i 2 -ci -d "${SHELL_FILES[@]}"
  check "shell style" shellcheck "${SHELL_FILES[@]}"
  check "JavaScript, HTML and CSS format" run_in_folder frontend \
    node "${NODE_TOOLS}/prettier/bin/prettier.cjs" --check .
  check "JavaScript style" run_in_folder frontend \
    node "${NODE_TOOLS}/eslint/bin/eslint.js" --max-warnings 0 .
  check "JavaScript types" run_in_folder frontend \
    node "${NODE_TOOLS}/typescript/bin/tsc"
  check "tests: data" run_in_folder data pytest -q tests
  check "tests: backend" run_in_folder backend pytest -q tests
  check "tests: database" run_in_folder database pytest -q tests
  check "tests: frontend" run_in_folder frontend node --test tests/app.test.mjs

  local status=0
  report || status=1
  # Print only a notice: the change may not alter what the article says.
  python scripts/check_article.py pending || status=1
  return "${status}"
}

main "$@"
