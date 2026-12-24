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


def _suma_por_celda(
    valores: np.ndarray, pos_anio: np.ndarray, pos_cod: np.ndarray, forma: tuple[int, int]
) -> np.ndarray:
    """Suma los valores de cada combinación de año y municipio."""
    plano = np.bincount(pos_anio * forma[1] + pos_cod, valores, minlength=forma[0] * forma[1])
    return plano.reshape(forma)


def aporte(
    real: np.ndarray, sin: np.ndarray, con: np.ndarray, anios: np.ndarray, codigos: np.ndarray,
    repeticiones: int = _REPETICIONES,
) -> Aporte:
    """Compara dos predicciones de las mismas filas.

    El bootstrap remuestrea a la vez años y municipios: los errores de un mismo año,
    o de un mismo municipio, no son independientes y tratarlos así daría intervalos
    demasiado estrechos. Las sumas por año y municipio se calculan una sola vez, y cada
    repetición solo las pondera.
    """
    pos_anio, unicos_anio = pd.factorize(anios)
    pos_cod, unicos_cod = pd.factorize(codigos)
    forma = (len(unicos_anio), len(unicos_cod))
    azar = np.random.default_rng(config.SEMILLA)
    veces_anio, veces_cod = (
        azar.multinomial(n, np.full(n, 1 / n), size=repeticiones).astype(float) for n in forma)

    def ponderar(valores: np.ndarray) -> np.ndarray:
        celdas = _suma_por_celda(valores, pos_anio, pos_cod, forma)
        return np.sum((veces_anio @ celdas) * veces_cod, axis=1)

    peso, suma = ponderar(np.ones(len(real))), ponderar(real)
    total = ponderar(real**2) - suma**2 / peso
    deltas = ponderar((real - sin) ** 2 - (real - con) ** 2) / total
    ic_inf, ic_sup = np.quantile(deltas, [0.025, 0.975])
    return Aporte(r2(real, sin), r2(real, con), float(ic_inf), float(ic_sup))
