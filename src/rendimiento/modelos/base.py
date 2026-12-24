"""Interfaz común de los modelos y líneas base."""

import dataclasses
from collections.abc import Callable
from typing import Protocol

import numpy as np
import pandas as pd


class Modelo(Protocol):
    """Todo modelo se ajusta con una tabla y predice rendimientos en t/ha."""

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estima los parámetros con los datos de entrenamiento."""

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        """Predice una fila de rendimiento por fila de entrada."""


@dataclasses.dataclass(frozen=True)
class Especificacion:
    """Un modelo con nombre: cómo crearlo y qué columnas recibe."""

    nombre: str
    crear: Callable[[], Modelo]
    columnas: tuple[str, ...]


class Columna:
    """Línea base que repite una columna, como el rendimiento del año anterior."""

    def __init__(self, columna: str):
        self._columna = columna

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        del x, y  # No hay nada que estimar.

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        return x[self._columna].to_numpy()


class PromedioEntrenamiento:
    """Línea base sin historial: el promedio de los datos de entrenamiento."""

    def __init__(self):
        self._media = np.nan

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        del x
        self._media = float(np.mean(y))

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        return np.full(len(x), self._media)
