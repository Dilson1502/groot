"""Mean of the nearest municipalities."""

import numpy as np
import pandas as pd

from src.transforms.location import distance

NEIGHBORS = 10


class NearestNeighbors:
    """Predicts with the simple mean of the k nearest municipalities."""

    def __init__(self, k: int = NEIGHBORS):
        self._k = k
        self._x = pd.DataFrame()
        self._y = np.empty(0)

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        self._x, self._y = x, np.asarray(y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        km = distance.distances_km(x["lat"], x["lon"], self._x["lat"], self._x["lon"])
        nearest = np.argsort(km, axis=1, kind="stable")[:, :self._k]
        return self._y[nearest].mean(axis=1)
