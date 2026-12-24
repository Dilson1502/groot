"""Common interface of the models."""

from collections.abc import Callable
import dataclasses
from typing import Protocol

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
