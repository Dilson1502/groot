"""Define the common interface of the models."""

from collections.abc import Callable
import dataclasses
from typing import Protocol
from typing import runtime_checkable

import numpy as np
import pandas as pd


class Model(Protocol):
    """Learn from a table and predict yields in t/ha."""

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimate the parameters.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predict yields.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One yield in t/ha per row.
        """


@runtime_checkable
class Repeatable(Model, Protocol):
    """Mark a slow model that always predicts the same with the same data."""

    def describe(self) -> str:
        """Describe every setting that can change its predictions.

        Returns:
            Equal texts only for models with equal settings.
        """


@dataclasses.dataclass(frozen=True)
class ModelSpec:
    """Name a model and its columns.

    Attributes:
        name: Name in the result tables.
        create: Creates the model.
        columns: Columns it receives.
    """

    name: str
    create: Callable[[], Model]
    columns: tuple[str, ...]
