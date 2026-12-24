"""Ways to split training and test data. Each scheme answers a different question."""

from collections.abc import Iterator
from typing import Protocol

import numpy as np
import pandas as pd

from src.config import settings

FUTURE_YEARS = "future years"
UNSEEN_MUNICIPALITY_WITH_HISTORY = "unseen municipality, with its own history"
UNSEEN_MUNICIPALITY_NO_HISTORY = "unseen municipality, without history"
UNSEEN_DEPARTMENT_WITH_HISTORY = "unseen department, with its own history"
UNSEEN_DEPARTMENT_NO_HISTORY = "unseen department, without history"
RANDOM_SPLIT = "random split"

Split = tuple[np.ndarray, np.ndarray]


class Scheme(Protocol):
    """Generates pairs of positions (training, test)."""

    def splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        """Goes through the splits of a table with code and year columns."""


class FutureYears:
    """Trains only with years before the predicted one.

    Tests every year with data from `first` on: a new year is included on its own.
    """

    def __init__(self, first: int = settings.FIRST_TEST_YEAR):
        self._first = first

    def splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        year = rows["year"].to_numpy()
        for test in np.unique(year[year >= self._first]):
            yield np.flatnonzero(year < test), np.flatnonzero(year == test)


class NewGroups:
    """Leaves out whole groups: municipalities or departments.

    Args:
        digits: Digits of the code that define the group (5 municipality, 2 department).
        parts: Number of parts, or None to leave out one group at a time.
    """

    def __init__(self, digits: int, parts: int | None):
        self._digits = digits
        self._parts = parts

    def splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        group = rows["code"].str[:self._digits]
        unique = np.sort(group.unique())
        shuffled = np.random.default_rng(settings.SEED).permutation(unique)
        for part in np.array_split(shuffled, self._parts or len(unique)):
            in_test = group.isin(part).to_numpy()
            yield np.flatnonzero(~in_test), np.flatnonzero(in_test)


class RandomSplit:
    """Mixes rows across years and municipalities. Only shows how misleading that is."""

    def __init__(self, parts: int = 5):
        self._parts = parts

    def splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        order = np.random.default_rng(settings.SEED).permutation(len(rows))
        for test in np.array_split(order, self._parts):
            yield np.setdiff1d(order, test), np.sort(test)
