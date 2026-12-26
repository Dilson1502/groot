"""Split the data in several ways, each for a different question."""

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

_RANDOM_PARTS = 5

Split = tuple[np.ndarray, np.ndarray]


class Scheme(Protocol):
    """Generate pairs of positions (training, test)."""

    def generate_splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        """Go through the splits of a table.

        Args:
            rows: Table with code and year.

        Returns:
            Positions of the training and test rows of each split.
        """


class FutureYears:
    """Train only with years before the predicted one.

    Tests every year with data from `first` on: a new year is included on its
    own.
    """

    def __init__(self, first: int = settings.FIRST_TEST_YEAR) -> None:
        """Create the scheme.

        Args:
            first: First test year.
        """
        self._first = first

    def generate_splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        """Go through the test years.

        Args:
            rows: Table with code and year.

        Yields:
            Positions of the training and test rows.
        """
        year = rows["year"].to_numpy()
        for test in np.unique(year[year >= self._first]):
            yield np.flatnonzero(year < test), np.flatnonzero(year == test)


class NewGroups:
    """Leave out whole groups: municipalities or departments."""

    def __init__(self, digits: int, parts: int | None) -> None:
        """Create the scheme.

        Args:
            digits: Digits of the code that define the group (5 for the
                municipality, 2 for the department).
            parts: Number of parts, or None to leave out one group at a time.
        """
        self._digits = digits
        self._parts = parts

    def generate_splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        """Go through the parts.

        Args:
            rows: Table with code and year.

        Yields:
            Positions of the training and test rows.
        """
        group = rows["code"].str[: self._digits]
        unique = np.sort(group.unique())
        shuffled = np.random.default_rng(settings.SEED).permutation(unique)
        for part in np.array_split(shuffled, self._parts or len(unique)):
            in_test = group.isin(part).to_numpy()
            yield np.flatnonzero(~in_test), np.flatnonzero(in_test)


class RandomSplit:
    """Mix all the rows, only to show how misleading that is."""

    def __init__(self, parts: int = _RANDOM_PARTS) -> None:
        """Create the scheme.

        Args:
            parts: Number of parts.
        """
        self._parts = parts

    def generate_splits(self, rows: pd.DataFrame) -> Iterator[Split]:
        """Go through the parts.

        Args:
            rows: Table with code and year.

        Yields:
            Positions of the training and test rows.
        """
        order = np.random.default_rng(settings.SEED).permutation(len(rows))
        for test in np.array_split(order, self._parts):
            yield np.setdiff1d(order, test), np.sort(test)
