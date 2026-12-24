#!/usr/bin/env bash
# Corre todas las fases. Salta las que ya están hechas; FORZAR=1 las repite salvo descargas.
# ACTUALIZAR=1 vuelve a pedir los datos que cambian cada mes y repite el análisis si cambiaron.
set -euo pipefail
mkdir -p logs
python -m rendimiento 2>&1 | tee -a logs/analisis.log
