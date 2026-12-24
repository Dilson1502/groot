#!/usr/bin/env bash
# Corre todas las fases. Salta las que ya están hechas; FORZAR=1 las repite salvo descargas.
set -euo pipefail
mkdir -p logs
python -m rendimiento 2>&1 | tee -a logs/analisis.log
