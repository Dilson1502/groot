"""Question 1: how much does climate add to the municipal history?"""

import functools
from typing import Any

import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling.evaluation import evaluator
from src.modeling.evaluation import metrics
from src.modeling.evaluation import schemes
from src.modeling.models import base as model_base
from src.modeling.models import learners
from src.services.experiments import base
from src.services.experiments import model_specs as specs

_OVER_HISTORY = (
    (specs.RIDGE_HISTORY, specs.RIDGE_HISTORY_CLIMATE),
    (specs.LGBM_HISTORY, specs.LGBM_HISTORY_CLIMATE),
)
_OVER_LOCATION = (
    (specs.RIDGE_LOCATION, specs.RIDGE_LOCATION_CLIMATE),
    (specs.LGBM_LOCATION, specs.LGBM_LOCATION_CLIMATE),
)
_COMPARISONS = {
    schemes.FUTURE_YEARS: _OVER_HISTORY,
    schemes.UNSEEN_MUNICIPALITY_WITH_HISTORY: _OVER_HISTORY,
    schemes.UNSEEN_DEPARTMENT_WITH_HISTORY: _OVER_HISTORY,
    schemes.UNSEEN_MUNICIPALITY_NO_HISTORY: _OVER_LOCATION,
    schemes.UNSEEN_DEPARTMENT_NO_HISTORY: _OVER_LOCATION,
}
_PREDICTION_COLUMNS = [
    "crop",
    "code",
    "year",
    "yield_t_ha",
    "lag1",
    "scheme",
    "model",
    "prediction",
]


class ClimateContribution:
    """Predictions of every scheme and what climate adds in each one."""

    name = "climate contribution"
    tables = ("predictions", "metrics", "climate_contribution")

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluates every scheme and compares the models in each one.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        predictions, contributions = [], []
        for crop, table in context.tables.items():
            adjusted = context.adjusted_years[crop]
            for name, (scheme, models) in self._plan(table).items():
                output = evaluator.predict(table.rows, scheme, models)
                predictions.append(output.assign(scheme=name))
                if name in _COMPARISONS:
                    wide = evaluator.by_model(output)
                    contributions += self._compare(crop, name, wide, adjusted)
            contributions += self._retrained(crop, table, adjusted)
        everything = pd.concat(predictions, ignore_index=True)
        return {
            "predictions": everything[_PREDICTION_COLUMNS],
            "metrics": self._metrics(everything),
            "climate_contribution": pd.DataFrame(contributions),
        }

    @staticmethod
    def _plan(
        table: modeling.ModelingTable,
    ) -> dict[str, tuple[schemes.Scheme, list[model_base.ModelSpec]]]:
        """Decides which models are evaluated in each scheme.

        Args:
            table: Modeling table.

        Returns:
            Scheme and models, by name of the scheme.
        """
        baselines, history = (
            specs.list_baseline_specs(),
            specs.list_history_specs(table),
        )
        no_history = specs.list_no_history_specs(table)
        climate_only = specs.build_climate_only_spec(table)
        municipalities = schemes.NewGroups(5, parts=5)
        departments = schemes.NewGroups(2, parts=None)
        return {
            schemes.FUTURE_YEARS: (
                schemes.FutureYears(),
                [
                    *baselines,
                    *history,
                    climate_only,
                    specs.build_panel_spec(table),
                ],
            ),
            schemes.UNSEEN_MUNICIPALITY_WITH_HISTORY: (
                municipalities,
                [*baselines, *history],
            ),
            schemes.UNSEEN_MUNICIPALITY_NO_HISTORY: (
                municipalities,
                no_history,
            ),
            schemes.UNSEEN_DEPARTMENT_WITH_HISTORY: (
                departments,
                [*baselines, *history],
            ),
            schemes.UNSEEN_DEPARTMENT_NO_HISTORY: (departments, no_history),
            schemes.RANDOM_SPLIT: (
                schemes.RandomSplit(),
                [*baselines, *history, climate_only],
            ),
        }

    @staticmethod
    def _compare(
        crop: str, scheme: str, wide: pd.DataFrame, adjusted: tuple[int, ...]
    ) -> list[dict[str, Any]]:
        """Compares the models without and with climate.

        Args:
            crop: Crop.
            scheme: Name of the scheme.
            wide: Result of `evaluator.by_model`.
            adjusted: Years with a uniform adjustment.

        Returns:
            One row per group of years and pair of models.
        """
        subsets = {base.ALL: wide}
        if scheme == schemes.FUTURE_YEARS:
            subsets = base.split_by_years(wide, adjusted)
        return [
            {
                "crop": crop,
                "scheme": scheme,
                "subset": subset,
                "without": without,
                "with_block": with_block,
                **base.build_contribution_row(rows, without, with_block),
            }
            for subset, rows in subsets.items()
            for without, with_block in _COMPARISONS[scheme]
        ]

    def _retrained(
        self,
        crop: str,
        table: modeling.ModelingTable,
        adjusted: tuple[int, ...],
    ) -> list[dict[str, Any]]:
        """Repeats future years without the doubtful years in training either.

        Args:
            crop: Crop.
            table: Modeling table.
            adjusted: Years with a uniform adjustment.

        Returns:
            One row per case and pair of models.
        """
        first_new = settings.LAST_YEAR_OLD_SERIES + 1
        cases: dict[str, tuple[int, ...]] = {
            f"without {first_new} {base.RETRAINED}": (first_new,)
        }
        if adjusted:
            cases[f"{base.WITHOUT_ADJUSTED_YEARS} {base.RETRAINED}"] = adjusted
        rows = []
        for name, left_out in cases.items():
            reduced = table.replace_rows(
                table.rows[~table.rows["year"].isin(left_out)]
            )
            wide = evaluator.by_model(
                evaluator.predict(
                    reduced.rows,
                    schemes.FutureYears(),
                    specs.list_history_specs(reduced),
                )
            )
            rows += [
                {
                    "crop": crop,
                    "scheme": schemes.FUTURE_YEARS,
                    "subset": name,
                    "without": without,
                    "with_block": with_block,
                    **base.build_contribution_row(wide, without, with_block),
                }
                for without, with_block in _COMPARISONS[schemes.FUTURE_YEARS]
            ]
        return rows

    @staticmethod
    def _metrics(predictions: pd.DataFrame) -> pd.DataFrame:
        """Computes the metrics of each model.

        Args:
            predictions: Predictions of every scheme.

        Returns:
            One row per scheme, crop and model.
        """
        groups = predictions.groupby(["scheme", "crop", "model"], sort=False)
        return pd.DataFrame([
            {
                "scheme": scheme,
                "crop": crop,
                "model": model,
                **metrics.summary(
                    g["yield_t_ha"].to_numpy(), g["prediction"].to_numpy()
                ),
            }
            for (scheme, crop, model), g in groups
        ])


class HyperparameterSensitivity:
    """What climate adds with two variants of each model."""

    name = "hyperparameter sensitivity"
    tables = ("hyperparameter_sensitivity",)

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluates the variants in future years.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        rows = []
        for crop, table in context.tables.items():
            variants = zip(
                learners.RIDGE_VARIANTS.items(),
                learners.LGBM_VARIANTS.items(),
                strict=True,
            )
            for (ridge_name, alpha), (lgbm_name, params) in variants:
                models = specs.list_history_specs(
                    table,
                    create_ridge=functools.partial(learners.Ridge, alpha),
                    create_lgbm=functools.partial(learners.Lgbm, params),
                )
                wide = evaluator.by_model(
                    evaluator.predict(table.rows, schemes.FutureYears(), models)
                )
                for variant, (without, with_block) in zip(
                    (ridge_name, lgbm_name), _OVER_HISTORY, strict=True
                ):
                    rows.append({
                        "crop": crop,
                        "variant": variant,
                        "without": without,
                        "with_block": with_block,
                        **base.build_contribution_row(
                            wide, without, with_block
                        ),
                    })
        return {"hyperparameter_sensitivity": pd.DataFrame(rows)}
