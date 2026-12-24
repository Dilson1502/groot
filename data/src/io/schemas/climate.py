"""Monthly climate data structures."""

import dataclasses

import numpy as np


@dataclasses.dataclass(frozen=True)
class MonthlyCube:
    """Monthly values: municipalities × variables × months since January of `first_year`.

    Attributes:
        codes: Municipality codes, in the order of the first axis.
        variables: Variable names, in the order of the second axis.
        first_year: Year of the first month.
        values: Array with the three axes.
        standardized: Whether the values are already anomalies (such as the ONI).
    """

    codes: tuple[str, ...]
    variables: tuple[str, ...]
    first_year: int
    values: np.ndarray
    standardized: bool = False

    @property
    def last_year(self) -> int:
        return self.first_year + self.values.shape[2] // 12 - 1

    def by_calendar_month(self) -> np.ndarray:
        """View with separate axes for the year and the month."""
        return self.values.reshape(*self.values.shape[:2], -1, 12)
