"""Promedio de los municipios más cercanos."""

import numpy as np
import pandas as pd

RADIO_TIERRA_KM = 6371.0
VECINOS = 10


def distancias_km(
    lat_a: np.ndarray, lon_a: np.ndarray, lat_b: np.ndarray, lon_b: np.ndarray
) -> np.ndarray:
    """Distancia ortodrómica entre cada punto de A (filas) y de B (columnas)."""
    lat_a, lon_a, lat_b, lon_b = (
        np.radians(np.asarray(v, dtype=float)) for v in (lat_a, lon_a, lat_b, lon_b))
    d_lat = lat_a[:, None] - lat_b[None, :]
    d_lon = lon_a[:, None] - lon_b[None, :]
    a = (np.sin(d_lat / 2) ** 2
         + np.cos(lat_a)[:, None] * np.cos(lat_b)[None, :] * np.sin(d_lon / 2) ** 2)
    return 2 * RADIO_TIERRA_KM * np.arcsin(np.sqrt(a))


class VecinosCercanos:
    """Predice con el promedio simple de los k municipios más cercanos."""

    def __init__(self, k: int = VECINOS):
        self._k = k
        self._x = pd.DataFrame()
        self._y = np.empty(0)

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        self._x, self._y = x, np.asarray(y)

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        km = distancias_km(x["lat"], x["lon"], self._x["lat"], self._x["lon"])
        cercanos = np.argsort(km, axis=1, kind="stable")[:, :self._k]
        return self._y[cercanos].mean(axis=1)
