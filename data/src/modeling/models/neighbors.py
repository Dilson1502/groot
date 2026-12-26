"""Predict with the nearest municipalities."""

import numpy as np
import pandas as pd

from src.transforms.location import distance

NEIGHBORS = 10


class NearestNeighbors:
    """Predict with the simple mean of the k nearest municipalities."""

    def __init__(self, k: int = NEIGHBORS) -> None:
        """Create the model.

        Args:
            k: Number of neighbors.
        """
        self._k = k
        self._x = pd.DataFrame()
        self._y = np.empty(0)

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Store the municipalities of the training data.

        Args:
            x: Table with `lat` and `lon`.
            y: Yield of each municipality.
        """
        self._x, self._y = x, np.asarray(y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Average the nearest municipalities.

        Args:
            x: Table with `lat` and `lon`.

        Returns:
            One yield per row.
        """
        km = distance.compute_distances_km(
            x["lat"], x["lon"], self._x["lat"], self._x["lon"]
        )
        nearest = np.argsort(km, axis=1, kind="stable")[:, : self._k]
        return self._y[nearest].mean(axis=1)
