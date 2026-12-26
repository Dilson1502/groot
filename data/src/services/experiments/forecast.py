"""Forecast of the next year with its limits, and its test in past years."""

from collections.abc import Callable
import dataclasses
import functools
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling.evaluation import metrics
from src.modeling.evaluation import ranges
from src.modeling.evaluation import schemes
from src.modeling.models import quantiles
from src.services.experiments import base
from src.transforms.features import context_blocks
from src.transforms.features import history
from src.transforms.features import modeling_table

_QUANTILE_COLUMNS = ["q10", "q25", "q50", "q75", "q90"]
_CENTER = "q50"
_PREVIOUS_YEAR = "lag1"


@dataclasses.dataclass(frozen=True)
class Method:
    """A way to predict the quantiles.

    Attributes:
        create: Creates the model.
        correct: What is done with the errors of earlier years.
    """

    create: Callable[[], quantiles.QuantileModel]
    correct: ranges.Correction


RIDGE = "ridge + past errors"
LGBM = "lgbm quantiles"
LGBM_CONFORMAL = "lgbm quantiles + past errors"
METHODS = {
    RIDGE: Method(quantiles.RepeatedPoint, ranges.add_errors),
    LGBM: Method(quantiles.LgbmQuantiles, ranges.unchanged),
    LGBM_CONFORMAL: Method(quantiles.LgbmQuantiles, ranges.conformal),
}
# Chosen by the criterion that was set before comparing; see DECISIONS.md.
CHOSEN = LGBM_CONFORMAL


def _fit_and_predict(
    create: Callable[[], quantiles.QuantileModel],
    known: pd.DataFrame,
    new: pd.DataFrame,
    columns: list[str],
) -> np.ndarray:
    """Trains a model and predicts other rows.

    Args:
        create: Creates the model.
        known: Rows with their yield.
        new: Rows to predict.
        columns: Features.

    Returns:
        Quantiles of `new`.
    """
    model = create()
    model.fit(known[columns], known["yield_t_ha"].to_numpy())
    return model.predict(new[columns])


class NextYearForecast:
    """Predicts the first year without data and tests the same method before."""

    name = "next year forecast"
    tables = (
        "forecasts",
        "forecast_comparison",
        "forecast_validation",
        "forecast_by_year",
    )

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Compares the methods in past years and predicts the next one.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        forecasts, comparison, validation, yearly = [], [], [], []
        for crop, table in context.tables.items():
            columns = list(table.columns(modeling_table.HISTORY))
            past = self._past_predictions(table.rows, columns)
            tested = {
                name: self._corrected(table.rows, past[method.create], method)
                for name, method in METHODS.items()
            }
            for name, rows in tested.items():
                comparison += self._compare(crop, name, rows)
            chosen = tested[CHOSEN]
            validation += self._validate(
                crop, chosen, context.adjusted_years[crop]
            )
            yearly += [
                {"crop": crop, "year": year, **self._hits(rows)}
                for year, rows in chosen.groupby(level="year")
            ]
            forecasts.append(self._forecast(context, crop, columns, past))
        return {
            "forecasts": pd.concat(forecasts, ignore_index=True),
            "forecast_comparison": pd.DataFrame(comparison),
            "forecast_validation": pd.DataFrame(validation),
            "forecast_by_year": pd.DataFrame(yearly),
        }

    @staticmethod
    def _past_predictions(
        rows: pd.DataFrame, columns: list[str]
    ) -> dict[Callable[[], quantiles.QuantileModel], np.ndarray]:
        """Predicts each test year with the years before it.

        Args:
            rows: Rows of the modeling table.
            columns: Features.

        Returns:
            Quantiles of every row, by model. They are missing before the first
            test year.
        """
        splits = list(schemes.FutureYears().splits(rows))
        models = list(dict.fromkeys(m.create for m in METHODS.values()))
        parts = iter(
            joblib.Parallel(n_jobs=settings.WORKERS)(
                joblib.delayed(_fit_and_predict)(
                    create, rows.iloc[train], rows.iloc[test], columns
                )
                for create in models
                for train, test in splits
            )
        )
        output = {}
        for create in models:
            values = np.full((len(rows), len(_QUANTILE_COLUMNS)), np.nan)
            for _, test in splits:
                values[test] = next(parts)
            output[create] = values
        return output

    @staticmethod
    def _corrected(
        rows: pd.DataFrame, predicted: np.ndarray, method: Method
    ) -> pd.DataFrame:
        """Gives each year the range that it would have had at the time.

        Args:
            rows: Rows of the modeling table.
            predicted: Quantiles from `_past_predictions`.
            method: Method.

        Returns:
            Actual yield, previous one and quantiles, indexed by code and year,
            of the years with enough earlier errors.
        """
        tested = np.isfinite(predicted).all(axis=1)
        known = rows[tested]
        limits = ranges.by_year(
            known["yield_t_ha"].to_numpy(),
            predicted[tested],
            known["year"].to_numpy(),
            method.correct,
        )
        output = known.set_index(["code", "year"])[
            ["yield_t_ha", _PREVIOUS_YEAR]
        ].rename(columns={"yield_t_ha": "actual"})
        output[_QUANTILE_COLUMNS] = limits
        return output.dropna(subset=_QUANTILE_COLUMNS)

    def _compare(
        self, crop: str, method: str, rows: pd.DataFrame
    ) -> list[dict[str, Any]]:
        """Measures a method in all the tested years and in the recent ones.

        Args:
            crop: Crop.
            method: Name of the method.
            rows: Result of `_corrected`.

        Returns:
            One row per group of years.
        """
        groups = {
            name: group
            for name, group in base.year_subsets(rows, ()).items()
            if not name.startswith("without")
        }
        return [
            {
                "crop": crop,
                "method": method,
                "subset": subset,
                "pinball_loss": ranges.pinball_loss(
                    group["actual"].to_numpy(),
                    group[_QUANTILE_COLUMNS].to_numpy(),
                ),
                **self._hits(group),
            }
            for subset, group in groups.items()
        ]

    @staticmethod
    def _forecast(
        context: modeling.ExperimentContext,
        crop: str,
        columns: list[str],
        past: dict[Callable[[], quantiles.QuantileModel], np.ndarray],
    ) -> pd.DataFrame:
        """Predicts the year after the last one with data.

        Args:
            context: Prepared data.
            crop: Crop.
            columns: Features.
            past: Result of `_past_predictions`.

        Returns:
            One row per municipality with a yield in the last year.
        """
        method, known = METHODS[CHOSEN], context.tables[crop].rows
        valid = context.valid[context.valid["crop"] == crop]
        rows = history.next_year(valid, context.last_year + 1)
        location = context.municipalities.set_index("code")[
            list(modeling_table.LOCATION_COLUMNS)
        ]
        rows = pd.concat([rows, context_blocks.fixed(location, rows)], axis=1)
        predicted = past[method.create]
        tested = np.isfinite(predicted).all(axis=1)
        limits = method.correct(
            _fit_and_predict(method.create, known, rows, columns),
            known["yield_t_ha"].to_numpy()[tested],
            predicted[tested],
        )
        output = rows[["code", "year"]].copy()
        output.insert(0, "crop", crop)
        output[_QUANTILE_COLUMNS] = np.maximum(limits, 0)
        return output

    @staticmethod
    def _hits(rows: pd.DataFrame) -> dict[str, float]:
        """Counts the yields inside and outside their range.

        Args:
            rows: Rows of `_corrected`.

        Returns:
            Number of rows, percentages and mean width.
        """
        actual = rows["actual"]
        below = 100 * (actual < rows["q10"]).mean()
        above = 100 * (actual > rows["q90"]).mean()
        inside = actual.between(rows["q25"], rows["q75"])
        return {
            "n": len(rows),
            "coverage_pct": 100 - below - above,
            "below_pct": below,
            "above_pct": above,
            "inner_coverage_pct": 100 * inside.mean(),
            "mean_width": (rows["q90"] - rows["q10"]).mean(),
        }

    def _validate(
        self, crop: str, tested: pd.DataFrame, adjusted: tuple[int, ...]
    ) -> list[dict[str, Any]]:
        """Measures the ranges and compares with repeating the previous year.

        Args:
            crop: Crop.
            tested: Result of `_corrected`.
            adjusted: Years with a uniform adjustment.

        Returns:
            One row per group of years.
        """
        output = []
        for subset, rows in base.year_subsets(tested, adjusted).items():
            mae = functools.partial(metrics.summary, rows["actual"].to_numpy())
            output.append({
                "crop": crop,
                "subset": subset,
                **self._hits(rows),
                **base.contribution_row(rows, _PREVIOUS_YEAR, _CENTER),
                "mae_without": mae(rows[_PREVIOUS_YEAR].to_numpy())["mae"],
                "mae_with": mae(rows[_CENTER].to_numpy())["mae"],
            })
        return output
