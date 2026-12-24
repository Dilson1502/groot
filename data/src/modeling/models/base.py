"""Common interface of the models."""

import dataclasses
from collections.abc import Callable
from typing import Protocol

import numpy as np
import pandas as pd


class Model(Protocol):
    """Every model is fitted with a table and predicts yields in t/ha."""

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimates the parameters with the training data."""

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predicts one yield per input row."""


@dataclasses.dataclass(frozen=True)
class ModelSpec:
    """A named model: how to create it and which columns it receives."""

    name: str
    create: Callable[[], Model]
    columns: tuple[str, ...]
