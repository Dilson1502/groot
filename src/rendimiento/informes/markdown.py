"""Escribe RESULTADOS.md a partir de las tablas."""

import pathlib

import pandas as pd


def escribir(ruta: pathlib.Path, tablas: dict[str, pd.DataFrame]) -> None:
    """Pendiente: se completa cuando se conocen los resultados."""
    del tablas
    ruta.write_text("# Resultados\n", encoding="utf-8", newline="\n")
