"""Forecast of several years ahead, and its test in past years."""

import dataclasses
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling.evaluation import ranges
from src.modeling.models import quantiles
from src.services.experiments import comparisons
from src.services.experiments import forecast
from src.transforms.eva import audit
from src.transforms.features import context_blocks
from src.transforms.features import history
from src.transforms.features import modeling_table

# Set before testing them; see DECISIONS.md.
HORIZONS = (1, 2, 3, 4, 5)
MIN_TESTED_YEARS = 4
MIN_COVERAGE_PCT = 75

_LAST_YIELD = "lag1"


@dataclasses.dataclass(frozen=True)
class _Horizon:
    """What is needed to forecast some years ahead.

    Attributes:
        crop: Crop.
        years_ahead: Years between the last known one and the forecast one.
        records: Valid records of the crop.
        rows: Result of `history.build_ahead`, with the location.
        columns: Features.
        past: Quantiles of the rows of past years, before correcting them.
            They are missing where there was no forecast.
        limits: The same quantiles, corrected with what was known at the time.
            They are also missing in the first years.
    """

    crop: str
    years_ahead: int
    records: pd.DataFrame
    rows: pd.DataFrame
    columns: list[str]
    past: np.ndarray
    limits: np.ndarray


class SeveralYearsForecast:
    """Forecasts each of the next years with its own models."""

    name = "forecast of several years"
    tables = (
        "forecasts",
        "horizon_validation",
        "horizon_by_year",
        "comparison_validation",
        "comparison_odds",
    )

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Tests every horizon in past years and forecasts the next ones.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name. The forecasts are only those of the
            horizons that are shown.
        """
        forecasts, validation, by_year = [], [], []
        comparison, odds = [], []
        for crop in context.tables:
            shown = True
            for years_ahead in HORIZONS:
                horizon = self._prepare(context, crop, years_ahead)
                row, yearly = self._test(horizon)
                passes = meets_rule(row)
                # The next year is shown by decision of the owner.
                shown = years_ahead == 1 or (shown and passes)
                validation.append({
                    **row,
                    "meets_rule": passes,
                    "shown": shown,
                })
                by_year += yearly
                counts, groups = self._compare(
                    horizon, context.adjusted_years[crop]
                )
                comparison += counts
                odds += groups
                if shown:
                    forecasts.append(self._forecast(horizon, context.last_year))
        return {
            "forecasts": pd.concat(forecasts, ignore_index=True),
            "horizon_validation": pd.DataFrame(validation),
            "horizon_by_year": pd.DataFrame(by_year),
            "comparison_validation": pd.DataFrame(comparison),
            "comparison_odds": pd.DataFrame(odds),
        }

    @staticmethod
    def _prepare(
        context: modeling.ExperimentContext, crop: str, years_ahead: int
    ) -> _Horizon:
        """Forecasts each past year with what was known at the time.

        Args:
            context: Prepared data.
            crop: Crop.
            years_ahead: Horizon.

        Returns:
            The horizon, with its quantiles.
        """
        valid = context.valid[context.valid["crop"] == crop]
        rows = history.build_ahead(valid, years_ahead)
        location = context.municipalities.set_index("code")[
            list(modeling_table.LOCATION_COLUMNS)
        ]
        rows = pd.concat([rows, context_blocks.fixed(location, rows)], axis=1)
        columns = list(
            context.tables[crop].join_columns(modeling_table.HISTORY)
        )
        year, known = rows["year"], rows["yield_t_ha"].notna()
        first = settings.FIRST_TEST_YEAR + years_ahead - 1
        tests = [
            (known & (year <= test - years_ahead), known & (year == test))
            for test in range(first, context.last_year + 1)
        ]
        create = forecast.METHODS[forecast.CHOSEN].create
        predicted = joblib.Parallel(n_jobs=settings.WORKERS)(
            joblib.delayed(forecast.fit_and_predict)(
                create, rows[before], rows[now], columns
            )
            for before, now in tests
        )
        past = np.full((len(rows), len(quantiles.QUANTILES)), np.nan)
        for (_, now), values in zip(tests, predicted, strict=True):
            past[now] = values
        tested = np.isfinite(past).all(axis=1)
        limits = np.full(past.shape, np.nan)
        limits[tested] = ranges.correct_by_year(
            rows.loc[tested, "yield_t_ha"].to_numpy(),
            past[tested],
            year[tested].to_numpy(),
            forecast.METHODS[forecast.CHOSEN].correct,
            years_ahead,
        )
        return _Horizon(crop, years_ahead, valid, rows, columns, past, limits)

    @staticmethod
    def _compare(
        horizon: _Horizon, adjusted_years: tuple[int, ...]
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Tests which of two municipalities yields more in past years.

        Args:
            horizon: Result of `_prepare`.
            adjusted_years: Years with a uniform adjustment.

        Returns:
            Rows of both tables of `comparisons.test`.
        """
        ready = np.isfinite(horizon.limits).all(axis=1)
        rows, limits = horizon.rows[ready], horizon.limits[ready]
        flags = audit.find_flags(horizon.records, adjusted_years)
        keys = zip(rows["code"], rows["year"], strict=True)
        return comparisons.test(
            pd.DataFrame({
                "code": rows["code"].to_numpy(),
                "year": rows["year"].to_numpy(),
                "actual": rows["yield_t_ha"].to_numpy(),
                "last": rows[_LAST_YIELD].to_numpy(),
                "low": limits[:, 0],
                "center": limits[:, limits.shape[1] // 2],
                "high": limits[:, -1],
                "is_own": [key not in flags for key in keys],
            }),
            {"crop": horizon.crop, "years_ahead": horizon.years_ahead},
        )

    @staticmethod
    def _test(
        horizon: _Horizon,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Measures the ranges and compares them with two simple ones.

        Args:
            horizon: Result of `_prepare`.

        Returns:
            Row of the horizon, and one row per tested year.
        """
        tested = np.isfinite(horizon.past).all(axis=1)
        rows, ahead = horizon.rows[tested], horizon.years_ahead
        actual, year = rows["yield_t_ha"].to_numpy(), rows["year"].to_numpy()
        limits = horizon.limits[tested]
        last = np.repeat(
            rows[[_LAST_YIELD]].to_numpy(), len(quantiles.QUANTILES), axis=1
        )
        repeated = ranges.correct_by_year(
            actual, last, year, ranges.add_errors, ahead
        )
        national = _national_ranges(horizon.records, year, ahead)
        ready = np.isfinite(limits).all(axis=1)
        key = {"crop": horizon.crop, "years_ahead": ahead}
        by_year: list[dict[str, Any]] = [
            {
                **key,
                "year": int(y),
                **ranges.count_hits(actual[year == y], limits[year == y]),
            }
            for y in np.unique(year[ready])
        ]
        worst = min(by_year, key=lambda row: row["coverage_pct"])
        return (
            {
                **key,
                "tested_years": len(by_year),
                "first_test_year": by_year[0]["year"],
                **ranges.count_hits(actual[ready], limits[ready]),
                "worst_year": worst["year"],
                "worst_coverage_pct": worst["coverage_pct"],
                **{
                    name: ranges.compute_pinball_loss(
                        actual[ready], values[ready]
                    )
                    for name, values in (
                        ("pinball_loss", limits),
                        ("pinball_last_yield", repeated),
                        ("pinball_national", national),
                    )
                },
            },
            by_year,
        )

    @staticmethod
    def _forecast(horizon: _Horizon, last_year: int) -> pd.DataFrame:
        """Forecasts a year without data.

        Args:
            horizon: Result of `_prepare`.
            last_year: Last year with data.

        Returns:
            One row per municipality with a yield in the last year.
        """
        method, rows = forecast.METHODS[forecast.CHOSEN], horizon.rows
        known = rows["yield_t_ha"].notna()
        new = rows[rows["year"] == last_year + horizon.years_ahead]
        tested = np.isfinite(horizon.past).all(axis=1)
        limits = method.correct(
            forecast.fit_and_predict(
                method.create, rows[known], new, horizon.columns
            ),
            rows["yield_t_ha"].to_numpy()[tested],
            horizon.past[tested],
        )
        output = new[["code", "year"]].copy()
        output.insert(0, "crop", horizon.crop)
        output[forecast.QUANTILE_COLUMNS] = np.maximum(limits, 0)
        return output


def _national_ranges(
    records: pd.DataFrame, years: np.ndarray, years_ahead: int
) -> np.ndarray:
    """Gives every municipality the quantiles of the known national yields.

    Args:
        records: Valid records of the crop.
        years: Year of each row to forecast.
        years_ahead: Horizon.

    Returns:
        Quantiles of each row to forecast.
    """
    output = np.empty((len(years), len(quantiles.QUANTILES)))
    for year in np.unique(years):
        is_known = records["year"] <= year - years_ahead
        past = records.loc[is_known, "yield_t_ha"]
        output[years == year] = np.quantile(past, quantiles.QUANTILES)
    return output


def meets_rule(row: dict[str, Any]) -> bool:
    """Applies the rule that was set before the test.

    Args:
        row: Row of a horizon in the validation table.

    Returns:
        Whether the horizon is reliable enough by itself.
    """
    simple = min(row["pinball_last_yield"], row["pinball_national"])
    return bool(
        row["tested_years"] >= MIN_TESTED_YEARS
        and row["coverage_pct"] >= MIN_COVERAGE_PCT
        and row["pinball_loss"] < simple
    )
