"""Predict several quantiles of the yield at once."""

from collections.abc import Callable
from typing import Protocol

import numpy as np
import pandas as pd

from src.modeling.models import base
from src.modeling.models import learners

QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9)


class QuantileModel(Protocol):
    """Predict one column per quantile of `QUANTILES`, in t/ha."""

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimate the parameters.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predict the quantiles.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One row per row of `x`, with its quantiles in ascending order.
        """


class RepeatedPoint:
    """Give the prediction of an ordinary model to every quantile.

    It only makes sense when the errors of earlier years are added later.
    """

    def __init__(
        self, create: Callable[[], base.Model] = learners.Ridge
    ) -> None:
        """Create the model.

        Args:
            create: Creates the ordinary model.
        """
        self._model = create()

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Fit the ordinary model.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        self._model.fit(x, y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Repeat the prediction.

        Args:
            x: Features, with the columns used in training.

        Returns:
            Equal columns, one per quantile.
        """
        point = self._model.predict(x)
        return np.repeat(point[:, None], len(QUANTILES), axis=1)


class LgbmQuantiles:
    """Train one LightGBM for each quantile."""

    def __init__(self) -> None:
        """Create the models, with the hyperparameters of the project."""
        self._models = [learners.Lgbm(quantile=q) for q in QUANTILES]

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Train every model.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        for model in self._models:
            model.fit(x, y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predict the quantiles, sorted because the models are independent.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One column per quantile.
        """
        return np.sort(
            np.column_stack([m.predict(x) for m in self._models]), axis=1
        )

    def describe(self) -> str:
        """Describe the settings of the model of each quantile.

        Returns:
            The descriptions, in order.
        """
        return "\n".join(m.describe() for m in self._models)
