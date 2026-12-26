#!/bin/bash
#
# Tells which parts of the app changed since a commit, to deploy only those.
#   scripts/changed_parts.sh COMMIT

set -euo pipefail

readonly PARTS=(database backend frontend)

#######################################
# Compares the folder of each part with the commit.
# Globals:
#   PARTS
# Arguments:
#   Commit of the last release that was deployed. When it is empty or unknown,
#   every part counts as changed.
# Outputs:
#   Writes one line per part, such as "backend=true", to stdout.
# Returns:
#   0, or non-zero when Git fails.
#######################################
main() {
  local base="${1:-}"
  local part status
  for part in "${PARTS[@]}"; do
    status=1
    if [[ -n "${base}" ]] && git cat-file -e "${base}^{commit}" 2>/dev/null; then
      status=0
      git diff --quiet "${base}" HEAD -- "${part}" || status="$?"
    fi
    case "${status}" in
      0) echo "${part}=false" ;;
      1) echo "${part}=true" ;;
      *) return "${status}" ;;
    esac
  done
}

main "$@"
