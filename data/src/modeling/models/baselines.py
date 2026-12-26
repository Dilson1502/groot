"""Define baselines that do not learn, or learn a single number."""

import numpy as np
import pandas as pd


class ColumnBaseline:
    """Repeat a column, such as the yield of the previous year."""

    def __init__(self, column: str) -> None:
        """Create the model.

        Args:
            column: Column to repeat.
        """
        self._column = column

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Skip the fit: there is nothing to estimate.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        del x, y

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Repeat the column.

        Args:
            x: Features, with the column.

        Returns:
            One yield in t/ha per row.
        """
        return x[self._column].to_numpy()


class TrainingMean:
    """Predict the mean of the training data: the baseline without history."""

    def __init__(self) -> None:
        """Create the model."""
        self._mean = np.nan

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Compute the mean.

        Args:
            x: Features of the training rows, which are not used.
            y: Yields in t/ha.
        """
        del x
        self._mean = float(np.mean(y))

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Repeat the mean.

        Args:
            x: Features, of which only the number of rows is used.

        Returns:
            One yield in t/ha per row.
        """
        return np.full(len(x), self._mean)
