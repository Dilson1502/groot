#!/usr/bin/env bash
# Runs every stage and skips the ones already done.
#   FORCE=1    repeats everything except the downloads.
#   REFRESH=1  requests again the data that change every month.
set -euo pipefail
mkdir -p logs
python -m src.main "$@" 2>&1 | tee -a logs/pipeline.log
