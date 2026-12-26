"""Build the rows of the forecast, and what its test in past years says."""

from collections.abc import Iterable
import dataclasses
from typing import Any

import pandas as pd

from src.config import settings
from src.io.schemas import serving
from src.services.experiments import base
from src.services.experiments import comparisons

# Subtract a margin of five points from the nominal 80%. It was set before the
# first test.
MIN_COVERAGE_PCT = 75

_DECIMALS = 3
_PCT_DECIMALS = 1


@dataclasses.dataclass(frozen=True)
class ForecastTest:
    """Tell how the forecast of a crop did in past years.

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
        """Tell whether it meets the rule set first; see DECISIONS.md."""
        return bool(
            self.everything["coverage_pct"] >= MIN_COVERAGE_PCT
            and self.recent["coverage_pct"] >= MIN_COVERAGE_PCT
            and self.everything["ci_low"] > 0
        )

    @property
    def worst(self) -> pd.Series:
        """Find the year in which the range contained the fewest yields."""
        return self.by_year.sort_values("coverage_pct", kind="stable").iloc[0]


def find_test(tables: dict[str, pd.DataFrame], crop: str) -> ForecastTest:
    """Find the test of a crop.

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


def build_validation(
    tables: dict[str, pd.DataFrame], crop: str
) -> serving.ForecastValidation:
    """Build the summary of the test of a crop.

    Args:
        tables: Delivered tables, by name.
        crop: Crop.

    Returns:
        The row of the crop.
    """
    everything = find_test(tables, crop).everything
    return serving.ForecastValidation(
        crop=crop,
        r2_previous_year=round(float(everything["r2_without"]), _DECIMALS),
        r2_model=round(float(everything["r2_with"]), _DECIMALS),
        ci_low=round(float(everything["ci_low"]), _DECIMALS),
        ci_high=round(float(everything["ci_high"]), _DECIMALS),
    )


def build_years(
    tables: dict[str, pd.DataFrame], last_year: int
) -> list[serving.ForecastYear]:
    """Build the test of each year that is shown.

    Args:
        tables: Delivered tables, by name.
        last_year: Last year with data.

    Returns:
        One row per crop and predicted year.
    """
    table = tables["horizon_validation"]
    rows: Iterable[Any] = table[table["shown"]].itertuples()
    return [
        serving.ForecastYear(
            crop=r.crop,
            year=last_year + r.years_ahead,
            tested_years=r.tested_years,
            coverage_pct=round(r.coverage_pct, _PCT_DECIMALS),
            inner_coverage_pct=round(r.inner_coverage_pct, _PCT_DECIMALS),
            worst_year=r.worst_year,
            worst_coverage_pct=round(r.worst_coverage_pct, _PCT_DECIMALS),
        )
        for r in rows
    ]


def _select_shown_comparisons(
    tables: dict[str, pd.DataFrame], name: str
) -> pd.DataFrame:
    """Keep the main count of the years that are shown.

    Args:
        tables: Delivered tables, by name.
        name: Table of the comparisons.

    Returns:
        Its rows.
    """
    horizons = tables["horizon_validation"]
    shown = horizons.loc[horizons["shown"], ["crop", "years_ahead"]]
    table = tables[name]
    own = table[table["figures"] == comparisons.OWN_FIGURES]
    return own.merge(shown, on=["crop", "years_ahead"])


def build_comparison_tests(
    tables: dict[str, pd.DataFrame], last_year: int
) -> list[serving.ComparisonTest]:
    """Build what can be said about two municipalities.

    Args:
        tables: Delivered tables, by name.
        last_year: Last year with data.

    Returns:
        One row per crop and predicted year.
    """
    rows: Iterable[Any] = _select_shown_comparisons(
        tables, "comparison_validation"
    ).itertuples()
    return [
        serving.ComparisonTest(
            crop=r.crop,
            year=last_year + r.years_ahead,
            favorite_supported=r.favorite_supported,
            floor_supported=r.floor_supported,
            ceiling_supported=r.ceiling_supported,
            score=round(r.score, _PCT_DECIMALS),
            ci_low=round(r.score_ci_low, _PCT_DECIMALS),
            ci_high=round(r.score_ci_high, _PCT_DECIMALS),
            last_yield_score=round(r.last_yield_score, _PCT_DECIMALS),
        )
        for r in rows
    ]


def build_comparison_odds(
    tables: dict[str, pd.DataFrame], last_year: int
) -> list[serving.ComparisonOdds]:
    """Build how often the higher central value won.

    Args:
        tables: Delivered tables, by name.
        last_year: Last year with data.

    Returns:
        One row per crop, predicted year and group with pairs.
    """
    rows: Iterable[Any] = _select_shown_comparisons(
        tables, "comparison_odds"
    ).itertuples()
    return [
        serving.ComparisonOdds(
            crop=r.crop,
            year=last_year + r.years_ahead,
            min_gap_pct=r.min_gap_pct,
            win_pct=round(r.win_pct, _PCT_DECIMALS),
            tie_pct=round(r.tie_pct, _PCT_DECIMALS),
            verdict=r.verdict,
        )
        for r in rows
        if r.n_pairs
    ]


def build_forecasts(
    tables: dict[str, pd.DataFrame], codes: set[str]
) -> list[serving.YieldForecast]:
    """Build the forecasts.

    Args:
        tables: Delivered tables, by name.
        codes: Municipalities to include.

    Returns:
        One row per municipality, crop and year.
    """
    rows: Iterable[Any] = tables["forecasts"].itertuples()
    return [
        serving.YieldForecast(
            code=r.code,
            crop=r.crop,
            year=r.year,
            low_t_ha=round(r.q10, _DECIMALS),
            inner_low_t_ha=round(r.q25, _DECIMALS),
            yield_t_ha=round(r.q50, _DECIMALS),
            inner_high_t_ha=round(r.q75, _DECIMALS),
            high_t_ha=round(r.q90, _DECIMALS),
        )
        for r in rows
        if r.code in codes
    ]
