"""Escritura de tablas con formato estable entre corridas."""

import logging
import pathlib

import pandas as pd

_LOG = logging.getLogger(__name__)


class EscritorTablas:
    """Guarda cada tabla según la extensión de su nombre."""

    def __init__(self, carpeta: pathlib.Path):
        self._carpeta = carpeta

    def guardar(self, tablas: dict[str, pd.DataFrame]) -> None:
        """Escribe CSV (UTF-8, punto decimal) o Parquet.

        Raises:
            ValueError: Si la extensión no se conoce.
        """
        for nombre, tabla in tablas.items():
            ruta = self._carpeta / nombre
            if ruta.suffix == ".csv":
                tabla.to_csv(
                    ruta, index=False, encoding="utf-8", float_format="%.6g", lineterminator="\n")
            elif ruta.suffix == ".parquet":
                tabla.to_parquet(ruta, index=False)
            else:
                raise ValueError(f"Extensión no prevista: {nombre}")
            _LOG.info("  %s: %d filas", nombre, len(tabla))
