"""Compare ways to forecast the next year with its limits."""

from collections.abc import Callable
import dataclasses
import functools
from typing import Any

import numpy as np
import pandas as pd

from src.io.schemas import modeling
from src.modeling import parallel
from src.modeling import training
from src.modeling.evaluation import metrics
from src.modeling.evaluation import ranges
from src.modeling.evaluation import schemes
from src.modeling.models import quantiles
from src.services.experiments import base
from src.transforms.features import modeling_table

QUANTILE_COLUMNS = ["q10", "q25", "q50", "q75", "q90"]
_CENTER = "q50"
_PREVIOUS_YEAR = "lag1"


@dataclasses.dataclass(frozen=True)
class Method:
    """Define a way to predict the quantiles.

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
    LGBM: Method(quantiles.LgbmQuantiles, ranges.keep_unchanged),
    LGBM_CONFORMAL: Method(quantiles.LgbmQuantiles, ranges.correct_conformally),
}
# Choose by the criterion that was set before comparing; see DECISIONS.md.
CHOSEN = LGBM_CONFORMAL


def fit_and_predict(
    create: Callable[[], quantiles.QuantileModel],
    known: pd.DataFrame,
    new: pd.DataFrame,
    columns: list[str],
) -> np.ndarray:
    """Train a model with the yields of some rows and predict other rows.

    Args:
        create: Creates the model.
        known: Rows with their yield.
        new: Rows to predict.
        columns: Features.

    Returns:
        Quantiles of `new`.
    """
    return training.fit_and_predict(
        create, known[columns], known["yield_t_ha"].to_numpy(), new[columns]
    )


class NextYearForecast:
    """Compare the methods in past years and test the chosen one."""

    name = "next year forecast"
    tables = (
        "forecast_comparison",
        "forecast_validation",
        "forecast_by_year",
    )

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Predict each past year with the ones before it.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        comparison, validation, yearly = [], [], []
        for crop, table in context.tables.items():
            columns = list(table.join_columns(modeling_table.HISTORY))
            past = self._predict_past(table.rows, columns)
            tested = {
                name: self._correct_past(
                    table.rows, past[method.create], method
                )
                for name, method in METHODS.items()
            }
            for name, rows in tested.items():
                comparison += self._compare(crop, name, rows)
            chosen = tested[CHOSEN]
            validation += self._validate(
                crop, chosen, context.adjusted_years[crop]
            )
            yearly += [
                {"crop": crop, "year": year, **self._count_hits(rows)}
                for year, rows in chosen.groupby(level="year")
            ]
        return {
            "forecast_comparison": pd.DataFrame(comparison),
            "forecast_validation": pd.DataFrame(validation),
            "forecast_by_year": pd.DataFrame(yearly),
        }

    @staticmethod
    def _predict_past(
        rows: pd.DataFrame, columns: list[str]
    ) -> dict[Callable[[], quantiles.QuantileModel], np.ndarray]:
        """Predict each test year with the years before it.

        Args:
            rows: Rows of the modeling table.
            columns: Features.

        Returns:
            Quantiles of every row, by model. They are missing before the first
            test year.
        """
        splits = list(schemes.FutureYears().generate_splits(rows))
        models = list(dict.fromkeys(m.create for m in METHODS.values()))
        parts = iter(
            parallel.run_calls(
                fit_and_predict,
                (
                    (create, rows.iloc[train], rows.iloc[test], columns)
                    for create in models
                    for train, test in splits
                ),
            )
        )
        output = {}
        for create in models:
            values = np.full((len(rows), len(QUANTILE_COLUMNS)), np.nan)
            for _, test in splits:
                values[test] = next(parts)
            output[create] = values
        return output

    @staticmethod
    def _correct_past(
        rows: pd.DataFrame, predicted: np.ndarray, method: Method
    ) -> pd.DataFrame:
        """Give each year the range that it would have had at the time.

        Args:
            rows: Rows of the modeling table.
            predicted: Quantiles from `_predict_past`.
            method: Method.

        Returns:
            Actual yield, previous one and quantiles, indexed by code and year,
            of the years with enough earlier errors.
        """
        tested = np.isfinite(predicted).all(axis=1)
        known = rows[tested]
        limits = ranges.correct_by_year(
            known["yield_t_ha"].to_numpy(),
            predicted[tested],
            known["year"].to_numpy(),
            method.correct,
        )
        output = known.set_index(["code", "year"])[
            ["yield_t_ha", _PREVIOUS_YEAR]
        ].rename(columns={"yield_t_ha": "actual"})
        output[QUANTILE_COLUMNS] = limits
        return output.dropna(subset=QUANTILE_COLUMNS)

    def _compare(
        self, crop: str, method: str, rows: pd.DataFrame
    ) -> list[dict[str, Any]]:
        """Measure a method in all the tested years and in the recent ones.

        Args:
            crop: Crop.
            method: Name of the method.
            rows: Result of `_correct_past`.

        Returns:
            One row per group of years.
        """
        groups = {
            name: group
            for name, group in base.split_by_years(rows, ()).items()
            if not name.startswith("without")
        }
        return [
            {
                "crop": crop,
                "method": method,
                "subset": subset,
                "pinball_loss": ranges.compute_pinball_loss(
                    group["actual"].to_numpy(),
                    group[QUANTILE_COLUMNS].to_numpy(),
                ),
                **self._count_hits(group),
            }
            for subset, group in groups.items()
        ]

    @staticmethod
    def _count_hits(rows: pd.DataFrame) -> dict[str, float]:
        """Count the yields inside and outside their range.

        Args:
            rows: Rows of `_correct_past`.

        Returns:
            Number of rows, percentages and mean width.
        """
        return ranges.count_hits(
            rows["actual"].to_numpy(), rows[QUANTILE_COLUMNS].to_numpy()
        )

    def _validate(
        self, crop: str, tested: pd.DataFrame, adjusted: tuple[int, ...]
    ) -> list[dict[str, Any]]:
        """Measure the ranges and compare with repeating the previous year.

        Args:
            crop: Crop.
            tested: Result of `_correct_past`.
            adjusted: Years with a uniform adjustment.

        Returns:
            One row per group of years.
        """
        output = []
        for subset, rows in base.split_by_years(tested, adjusted).items():
            mae = functools.partial(
                metrics.summarize_errors, rows["actual"].to_numpy()
            )
            output.append({
                "crop": crop,
                "subset": subset,
                **self._count_hits(rows),
                **base.build_contribution_row(rows, _PREVIOUS_YEAR, _CENTER),
                "mae_without": mae(rows[_PREVIOUS_YEAR].to_numpy())["mae"],
                "mae_with": mae(rows[_CENTER].to_numpy())["mae"],
            })
        return output
