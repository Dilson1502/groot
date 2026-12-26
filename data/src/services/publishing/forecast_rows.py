"""Rows of the forecast, and what its test in past years says."""

from collections.abc import Iterable
import dataclasses
from typing import Any

import pandas as pd

from src.config import settings
from src.io.schemas import serving
from src.services.experiments import base

# The nominal 80% minus a margin of five points, set before the first test.
MIN_COVERAGE_PCT = 75


@dataclasses.dataclass(frozen=True)
class ForecastTest:
    """How the forecast of a crop did in past years.

    Attributes:
        everything: Row of the validation table with every tested year.
        recent: Row with the years since the reporting system changed.
        by_year: Rows of the crop in the table by year.
    """

    everything: pd.Series
    recent: pd.Series
    by_year: pd.DataFrame

    @property
    def meets_first_rule(self) -> bool:
        """Whether it meets the rule that was set first; see DECISIONS.md."""
        return bool(
            self.everything["coverage_pct"] >= MIN_COVERAGE_PCT
            and self.recent["coverage_pct"] >= MIN_COVERAGE_PCT
            and self.everything["ci_low"] > 0
        )

    @property
    def worst(self) -> pd.Series:
        """Year in which the range contained the fewest yields."""
        return self.by_year.sort_values("coverage_pct", kind="stable").iloc[0]


def find_test(tables: dict[str, pd.DataFrame], crop: str) -> ForecastTest:
    """Finds the test of a crop.

    Args:
        tables: Delivered tables, by name.
        crop: Crop.

    Returns:
        Its rows.
    """
    yearly = tables["forecast_by_year"]
    by_year = yearly[yearly["crop"] == crop]
    groups = tables["forecast_validation"]
    own = groups[groups["crop"] == crop]
    recent = f"{settings.LAST_YEAR_OLD_SERIES + 1}-{by_year['year'].max()}"
    return ForecastTest(
        own[own["subset"] == base.ALL].iloc[0],
        own[own["subset"] == recent].iloc[0],
        by_year,
    )


def validation(
    tables: dict[str, pd.DataFrame], crop: str
) -> serving.ForecastValidation:
    """Builds the summary of the test of a crop.

    Args:
        tables: Delivered tables, by name.
        crop: Crop.

    Returns:
        The row of the crop.
    """
    test = find_test(tables, crop)
    everything, worst = test.everything, test.worst
    return serving.ForecastValidation(
        crop=crop,
        year=int(test.by_year["year"].max()) + 1,
        first_test_year=int(test.by_year["year"].min()),
        coverage_pct=round(float(everything["coverage_pct"]), 1),
        inner_coverage_pct=round(float(everything["inner_coverage_pct"]), 1),
        worst_year=int(worst["year"]),
        worst_coverage_pct=round(float(worst["coverage_pct"]), 1),
        r2_previous_year=round(float(everything["r2_without"]), 3),
        r2_model=round(float(everything["r2_with"]), 3),
        ci_low=round(float(everything["ci_low"]), 3),
        ci_high=round(float(everything["ci_high"]), 3),
    )


def forecasts(
    tables: dict[str, pd.DataFrame], codes: set[str]
) -> list[serving.YieldForecast]:
    """Builds the forecasts.

    Args:
        tables: Delivered tables, by name.
        codes: Municipalities to include.

    Returns:
        One row per municipality and crop.
    """
    rows: Iterable[Any] = tables["forecasts"].itertuples()
    return [
        serving.YieldForecast(
            code=r.code,
            crop=r.crop,
            low_t_ha=round(r.q10, 3),
            inner_low_t_ha=round(r.q25, 3),
            yield_t_ha=round(r.q50, 3),
            inner_high_t_ha=round(r.q75, 3),
            high_t_ha=round(r.q90, 3),
        )
        for r in rows
        if r.code in codes
    ]
