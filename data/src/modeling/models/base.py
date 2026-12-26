"""Common interface of the models."""

from collections.abc import Callable
import dataclasses
from typing import Protocol
from typing import runtime_checkable

import numpy as np
import pandas as pd


class Model(Protocol):
    """Every model is fitted with a table and predicts yields in t/ha."""

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimates the parameters.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predicts yields.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One yield in t/ha per row.
        """


@runtime_checkable
class Repeatable(Model, Protocol):
    """A slow model that always gives the same predictions for the same data."""

    def description(self) -> str:
        """Describes every setting that can change its predictions.

        Returns:
            Equal texts only for models with equal settings.
        """


@dataclasses.dataclass(frozen=True)
class ModelSpec:
    """A named model.

    Attributes:
        name: Name in the result tables.
        create: Creates the model.
        columns: Columns it receives.
    """

    name: str
    create: Callable[[], Model]
    columns: tuple[str, ...]
