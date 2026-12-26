"""Models that predict several quantiles of the yield at once."""

from collections.abc import Callable
from typing import Protocol

import numpy as np
import pandas as pd

from src.modeling.models import base
from src.modeling.models import learners

QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9)


class QuantileModel(Protocol):
    """Predicts one column per quantile of `QUANTILES`, in t/ha."""

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimates the parameters.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predicts the quantiles.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One row per row of `x`, with its quantiles in ascending order.
        """


class RepeatedPoint:
    """Gives the prediction of an ordinary model to every quantile.

    It only makes sense when the errors of earlier years are added later.
    """

    def __init__(
        self, create: Callable[[], base.Model] = learners.Ridge
    ) -> None:
        """Creates the model.

        Args:
            create: Creates the ordinary model.
        """
        self._model = create()

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Fits the ordinary model.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        self._model.fit(x, y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Repeats the prediction.

        Args:
            x: Features, with the columns used in training.

        Returns:
            Equal columns, one per quantile.
        """
        point = self._model.predict(x)
        return np.repeat(point[:, None], len(QUANTILES), axis=1)


class LgbmQuantiles:
    """One LightGBM trained for each quantile."""

    def __init__(self) -> None:
        """Creates the models, with the hyperparameters of the project."""
        self._models = [learners.Lgbm(quantile=q) for q in QUANTILES]

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Trains every model.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        for model in self._models:
            model.fit(x, y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predicts the quantiles, sorted because the models are independent.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One column per quantile.
        """
        return np.sort(
            np.column_stack([m.predict(x) for m in self._models]), axis=1
        )

    def description(self) -> str:
        """Describes the settings of the model of each quantile.

        Returns:
            The descriptions, in order.
        """
        return "\n".join(m.description() for m in self._models)
