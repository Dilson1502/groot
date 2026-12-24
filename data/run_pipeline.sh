#!/bin/bash
#
# Runs every stage of the pipeline and skips the ones already done.

set -euo pipefail

readonly LOG_FILE="logs/pipeline.log"

#######################################
# Runs the pipeline and keeps a copy of its messages.
# Globals:
#   FORCE: 1 repeats everything except the downloads.
#   REFRESH: 1 requests again the data that change every month.
#   LOG_FILE
# Arguments:
#   Options of src.main, such as --download-only.
# Outputs:
#   Writes the messages to stdout and to LOG_FILE.
# Returns:
#   0 when every stage finishes, non-zero on error.
#######################################
main() {
  mkdir -p "$(dirname "${LOG_FILE}")"
  python -m src.main "$@" 2>&1 | tee -a "${LOG_FILE}"
}

main "$@"
