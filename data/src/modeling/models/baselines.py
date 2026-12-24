"""Baselines that do not learn, or learn a single number."""

import numpy as np
import pandas as pd


class ColumnBaseline:
    """Repeats a column, such as the yield of the previous year."""

    def __init__(self, column: str) -> None:
        """Creates the model.

        Args:
            column: Column to repeat.
        """
        self._column = column

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Does nothing: there is nothing to estimate.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        del x, y  # There is nothing to estimate.

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Repeats the column.

        Args:
            x: Features, with the column.

        Returns:
            One yield in t/ha per row.
        """
        return x[self._column].to_numpy()


class TrainingMean:
    """Baseline without history: the mean of the training data."""

    def __init__(self) -> None:
        """Creates the model."""
        self._mean = np.nan

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Computes the mean.

        Args:
            x: Features of the training rows, which are not used.
            y: Yields in t/ha.
        """
        del x
        self._mean = float(np.mean(y))

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Repeats the mean.

        Args:
            x: Features, of which only the number of rows is used.

        Returns:
            One yield in t/ha per row.
        """
        return np.full(len(x), self._mean)
