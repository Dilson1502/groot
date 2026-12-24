"""Baselines that do not learn, or learn a single number."""

import numpy as np
import pandas as pd


class ColumnBaseline:
    """Repeats a column, such as the yield of the previous year."""

    def __init__(self, column: str):
        self._column = column

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        del x, y  # There is nothing to estimate.

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return x[self._column].to_numpy()


class TrainingMean:
    """Baseline without history: the mean of the training data."""

    def __init__(self):
        self._mean = np.nan

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        del x
        self._mean = float(np.mean(y))

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return np.full(len(x), self._mean)
