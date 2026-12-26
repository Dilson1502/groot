"""Forecast several years ahead, and test it in past years."""

import dataclasses
from typing import Any

import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling import parallel
from src.modeling.evaluation import ranges
from src.modeling.models import quantiles
from src.services.experiments import comparisons
from src.services.experiments import forecast
from src.transforms.eva import audit
from src.transforms.features import context_blocks
from src.transforms.features import history
from src.transforms.features import modeling_table

# Keep these values: they were set before testing them; see DECISIONS.md.
HORIZONS = (1, 2, 3, 4, 5)
MIN_TESTED_YEARS = 4
MIN_COVERAGE_PCT = 75

_LAST_YIELD = "lag1"


@dataclasses.dataclass(frozen=True)
class _Horizon:
    """Hold what is needed to forecast some years ahead.

    Attributes:
        crop: Crop.
        years_ahead: Years between the last known one and the forecast one.
        records: Valid records of the crop.
        rows: Result of `_describe`.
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


def _describe(
    records: pd.DataFrame, location: pd.DataFrame, years_ahead: int
) -> pd.DataFrame:
    """Join each year with what was known some years before.

    Args:
        records: Valid records of the crop.
        location: Coordinates and elevation, by code.
        years_ahead: Horizon.

    Returns:
        Result of `history.build_ahead`, with the location.
    """
    rows = history.build_ahead(records, years_ahead)
    return pd.concat(
        [rows, context_blocks.repeat_fixed(location, rows)], axis=1
    )


def _split_past_tests(
    rows: pd.DataFrame, years_ahead: int, last_year: int
) -> list[tuple[pd.Series, pd.Series]]:
    """Separate, for each past year, what was known from what is forecast.

    Args:
        rows: Result of `_describe`.
        years_ahead: Horizon.
        last_year: Last year with data.

    Returns:
        Training and test rows of each year.
    """
    year, known = rows["year"], rows["yield_t_ha"].notna()
    first = settings.FIRST_TEST_YEAR + years_ahead - 1
    return [
        (known & (year <= test - years_ahead), known & (year == test))
        for test in range(first, last_year + 1)
    ]


def _correct_past_limits(
    rows: pd.DataFrame, past: np.ndarray, years_ahead: int
) -> np.ndarray:
    """Correct the quantiles of the past years.

    Args:
        rows: Result of `_describe`.
        past: Quantiles of each row, missing where there was no forecast.
        years_ahead: Horizon.

    Returns:
        The quantiles, corrected with what was known at the time.
    """
    tested = np.isfinite(past).all(axis=1)
    limits = np.full(past.shape, np.nan)
    limits[tested] = ranges.correct_by_year(
        rows.loc[tested, "yield_t_ha"].to_numpy(),
        past[tested],
        rows.loc[tested, "year"].to_numpy(),
        forecast.METHODS[forecast.CHOSEN].correct,
        years_ahead,
    )
    return limits


class SeveralYearsForecast:
    """Forecast each of the next years with its own models."""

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
        """Test every horizon in past years and forecast the next ones.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name. The forecasts are only those of the
            horizons that are shown.
        """
        horizons = self._prepare(context)
        compared = parallel.run_calls(
            self._compare,
            ((h, context.adjusted_years[h.crop]) for h in horizons),
        )
        validation, by_year, shown_horizons = [], [], []
        shown = True
        for horizon in horizons:
            row, yearly = self._test(horizon)
            passes = apply_rule(row)
            # Show the next year always, by decision of the owner.
            shown = horizon.years_ahead == 1 or (shown and passes)
            validation.append({**row, "meets_rule": passes, "shown": shown})
            by_year += yearly
            if shown:
                shown_horizons.append(horizon)
        forecasts = parallel.run_calls(
            self._forecast, ((h, context.last_year) for h in shown_horizons)
        )
        comparison = [row for counts, _ in compared for row in counts]
        odds = [row for _, groups in compared for row in groups]
        return {
            "forecasts": pd.concat(forecasts, ignore_index=True),
            "horizon_validation": pd.DataFrame(validation),
            "horizon_by_year": pd.DataFrame(by_year),
            "comparison_validation": pd.DataFrame(comparison),
            "comparison_odds": pd.DataFrame(odds),
        }

    @staticmethod
    def _prepare(context: modeling.ExperimentContext) -> list[_Horizon]:
        """Forecast each past year with what was known at the time.

        Args:
            context: Prepared data.

        Returns:
            Every horizon of every crop, in order, with its quantiles.
        """
        location = context.municipalities.set_index("code")[
            list(modeling_table.LOCATION_COLUMNS)
        ]
        keys = [(crop, ahead) for crop in context.tables for ahead in HORIZONS]
        records = {
            crop: context.valid[context.valid["crop"] == crop]
            for crop in context.tables
        }
        columns = {
            crop: list(table.join_columns(modeling_table.HISTORY))
            for crop, table in context.tables.items()
        }
        tables = parallel.run_calls(
            _describe,
            ((records[crop], location, ahead) for crop, ahead in keys),
        )
        tests = [
            _split_past_tests(rows, ahead, context.last_year)
            for (_, ahead), rows in zip(keys, tables, strict=True)
        ]
        create = forecast.METHODS[forecast.CHOSEN].create
        predicted = iter(
            parallel.run_calls(
                forecast.fit_and_predict,
                (
                    (create, rows[before], rows[now], columns[crop])
                    for (crop, _), rows, years in zip(
                        keys, tables, tests, strict=True
                    )
                    for before, now in years
                ),
            )
        )
        output = []
        for (crop, ahead), rows, years in zip(keys, tables, tests, strict=True):
            past = np.full((len(rows), len(quantiles.QUANTILES)), np.nan)
            for _, now in years:
                past[now] = next(predicted)
            output.append(
                _Horizon(
                    crop,
                    ahead,
                    records[crop],
                    rows,
                    columns[crop],
                    past,
                    _correct_past_limits(rows, past, ahead),
                )
            )
        return output

    @staticmethod
    def _compare(
        horizon: _Horizon, adjusted_years: tuple[int, ...]
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Test which of two municipalities yields more in past years.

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
        """Measure the ranges and compare them with two simple ones.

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
        national = _compute_national_ranges(horizon.records, year, ahead)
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
        """Forecast a year without data.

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


def _compute_national_ranges(
    records: pd.DataFrame, years: np.ndarray, years_ahead: int
) -> np.ndarray:
    """Give every municipality the quantiles of the known national yields.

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


def apply_rule(row: dict[str, Any]) -> bool:
    """Apply the rule that was set before the test.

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
