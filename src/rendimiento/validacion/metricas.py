"""Métricas de error e intervalos por bootstrap de años y municipios."""

import dataclasses

import numpy as np
import pandas as pd

from rendimiento import config

_REPETICIONES = 2000


def r2(real: np.ndarray, pred: np.ndarray) -> float:
    """R² frente al promedio de las filas evaluadas."""
    return 1 - np.sum((real - pred) ** 2) / np.sum((real - np.mean(real)) ** 2)


def resumen(real: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    error = real - pred
    return {
        "n": len(real), "R2": r2(real, pred), "RMSE": float(np.sqrt(np.mean(error**2))),
        "MAE": float(np.mean(np.abs(error))),
    }


@dataclasses.dataclass(frozen=True)
class Aporte:
    """Cambio de R² al añadir un bloque, con intervalo del 95 %."""

    r2_sin: float
    r2_con: float
    ic_inf: float
    ic_sup: float

    @property
    def delta(self) -> float:
        return self.r2_con - self.r2_sin


def aporte(
    real: np.ndarray, sin: np.ndarray, con: np.ndarray, anios: np.ndarray, codigos: np.ndarray,
    repeticiones: int = _REPETICIONES,
) -> Aporte:
    """Compara dos predicciones de las mismas filas.

    El bootstrap remuestrea a la vez años y municipios: los errores de un mismo año,
    o de un mismo municipio, no son independientes y tratarlos así daría intervalos
    demasiado estrechos.
    """
    pos_anio, unicos_anio = pd.factorize(anios)
    pos_cod, unicos_cod = pd.factorize(codigos)
    azar = np.random.default_rng(config.SEMILLA)
    error_sin, error_con = (real - sin) ** 2, (real - con) ** 2
    deltas = np.empty(repeticiones)
    for i in range(repeticiones):
        veces_anio = np.bincount(
            azar.integers(len(unicos_anio), size=len(unicos_anio)), minlength=len(unicos_anio))
        veces_cod = np.bincount(
            azar.integers(len(unicos_cod), size=len(unicos_cod)), minlength=len(unicos_cod))
        peso = veces_anio[pos_anio] * veces_cod[pos_cod]
        media = np.average(real, weights=peso)
        total = np.sum(peso * (real - media) ** 2)
        deltas[i] = np.sum(peso * (error_sin - error_con)) / total
    ic_inf, ic_sup = np.quantile(deltas, [0.025, 0.975])
    return Aporte(r2(real, sin), r2(real, con), float(ic_inf), float(ic_sup))
