"""Formas de separar entrenamiento y prueba. Cada esquema responde otra pregunta."""

from collections.abc import Iterator
from typing import Protocol

import numpy as np
import pandas as pd

from rendimiento import config

ANIOS_FUTUROS = "años futuros"
MUNICIPIO_CON_HISTORIAL = "municipio nunca visto, con historial propio"
MUNICIPIO_SIN_HISTORIAL = "municipio nunca visto, sin historial"
DEPARTAMENTO_CON_HISTORIAL = "departamento nunca visto, con historial propio"
DEPARTAMENTO_SIN_HISTORIAL = "departamento nunca visto, sin historial"
ALEATORIA = "división aleatoria"

Particion = tuple[np.ndarray, np.ndarray]


class Esquema(Protocol):
    """Genera pares de posiciones (entrenamiento, prueba)."""

    def particiones(self, filas: pd.DataFrame) -> Iterator[Particion]:
        """Recorre las particiones de una tabla con columnas cod y anio."""


class AniosFuturos:
    """Entrena solo con años anteriores al que se predice.

    Prueba todos los años con datos a partir de `desde`: un año nuevo entra solo.
    """

    def __init__(self, desde: int = config.PRIMER_ANIO_PRUEBA):
        self._desde = desde

    def particiones(self, filas: pd.DataFrame) -> Iterator[Particion]:
        anio = filas["anio"].to_numpy()
        for prueba in np.unique(anio[anio >= self._desde]):
            yield np.flatnonzero(anio < prueba), np.flatnonzero(anio == prueba)


class GruposNuevos:
    """Deja fuera grupos completos: municipios o departamentos.

    Args:
        digitos: Dígitos del código DANE que definen el grupo (5 municipio, 2 departamento).
        partes: Número de partes, o None para dejar fuera un grupo cada vez.
    """

    def __init__(self, digitos: int, partes: int | None):
        self._digitos = digitos
        self._partes = partes

    def particiones(self, filas: pd.DataFrame) -> Iterator[Particion]:
        grupo = filas["cod"].str[:self._digitos]
        unicos = np.sort(grupo.unique())
        barajados = np.random.default_rng(config.SEMILLA).permutation(unicos)
        for parte in np.array_split(barajados, self._partes or len(unicos)):
            en_prueba = grupo.isin(parte).to_numpy()
            yield np.flatnonzero(~en_prueba), np.flatnonzero(en_prueba)


class Aleatoria:
    """Mezcla filas sin respetar años ni municipios. Solo muestra cuánto engaña."""

    def __init__(self, partes: int = 5):
        self._partes = partes

    def particiones(self, filas: pd.DataFrame) -> Iterator[Particion]:
        orden = np.random.default_rng(config.SEMILLA).permutation(len(filas))
        for prueba in np.array_split(orden, self._partes):
            yield np.setdiff1d(orden, prueba), np.sort(prueba)
