"""Define the structures of the monthly climate."""

import dataclasses

import numpy as np

from src.config import units


@dataclasses.dataclass(frozen=True)
class MonthlyCube:
    """Hold monthly values by municipality, variable and month.

    Attributes:
        codes: Municipality codes, in the order of the first axis.
        variables: Variable names, in the order of the second axis.
        first_year: Year of the first month.
        values: Array with the three axes; months start in January.
        standardized: Whether the values are already anomalies (such as the
            ONI).
    """

    codes: tuple[str, ...]
    variables: tuple[str, ...]
    first_year: int
    values: np.ndarray
    standardized: bool = False

    @property
    def last_year(self) -> int:
        """Give the year of the last month."""
        years = self.values.shape[2] // units.MONTHS_PER_YEAR
        return self.first_year + years - 1

    def split_by_calendar_month(self) -> np.ndarray:
        """Split the time axis into year and calendar month.

        Returns:
            View with four axes: municipality, variable, year and month.
        """
        return self.values.reshape(
            *self.values.shape[:2], -1, units.MONTHS_PER_YEAR
        )
