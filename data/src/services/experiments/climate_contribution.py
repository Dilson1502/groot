"""Answer question 1: how much does climate add to the municipal history?"""

import functools
from typing import Any

import pandas as pd

from src.config import settings
from src.config import units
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
_MUNICIPALITY_PARTS = 5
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
    """Predict with every scheme and measure what climate adds in each one."""

    name = "climate contribution"
    tables = ("predictions", "metrics", "climate_contribution")

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluate every scheme and compare the models in each one.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        evaluations = {
            (crop, name): evaluation
            for crop, table in context.tables.items()
            for name, evaluation in (
                *self._plan_schemes(table).items(),
                *self._plan_retrained(
                    table, context.adjusted_years[crop]
                ).items(),
            )
        }
        outputs = evaluator.predict(list(evaluations.values()))
        predictions, contributions = [], []
        for (crop, name), output in zip(evaluations, outputs, strict=True):
            wide = evaluator.pivot_by_model(output)
            if name.endswith(base.RETRAINED):
                contributions += self._compare(
                    crop, schemes.FUTURE_YEARS, {name: wide}
                )
                continue
            predictions.append(output.assign(scheme=name))
            if name == schemes.FUTURE_YEARS:
                subsets = base.split_by_years(
                    wide, context.adjusted_years[crop]
                )
            else:
                subsets = {base.ALL: wide}
            if name in _COMPARISONS:
                contributions += self._compare(crop, name, subsets)
        everything = pd.concat(predictions, ignore_index=True)
        return {
            "predictions": everything[_PREDICTION_COLUMNS],
            "metrics": self._compute_metrics(everything),
            "climate_contribution": pd.DataFrame(contributions),
        }

    @staticmethod
    def _plan_schemes(
        table: modeling.ModelingTable,
    ) -> dict[str, evaluator.Evaluation]:
        """Decide which models are evaluated in each scheme.

        Args:
            table: Modeling table.

        Returns:
            What to evaluate, by name of the scheme.
        """
        baselines, history = (
            specs.list_baseline_specs(),
            specs.list_history_specs(table),
        )
        no_history = specs.list_no_history_specs(table)
        climate_only = specs.build_climate_only_spec(table)
        municipalities = schemes.NewGroups(
            units.MUNICIPALITY_DIGITS, parts=_MUNICIPALITY_PARTS
        )
        departments = schemes.NewGroups(units.DEPARTMENT_DIGITS, parts=None)
        plan: dict[str, tuple[schemes.Scheme, list[model_base.ModelSpec]]] = {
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
        return {
            name: evaluator.Evaluation(table.rows, scheme, models)
            for name, (scheme, models) in plan.items()
        }

    @staticmethod
    def _plan_retrained(
        table: modeling.ModelingTable, adjusted: tuple[int, ...]
    ) -> dict[str, evaluator.Evaluation]:
        """Repeat future years without the doubtful years in training either.

        Args:
            table: Modeling table.
            adjusted: Years with a uniform adjustment.

        Returns:
            What to evaluate, by name of the case, which ends in
            `base.RETRAINED`.
        """
        first_new = settings.LAST_YEAR_OLD_SERIES + 1
        cases: dict[str, tuple[int, ...]] = {
            f"without {first_new} {base.RETRAINED}": (first_new,)
        }
        if adjusted:
            cases[f"{base.WITHOUT_ADJUSTED_YEARS} {base.RETRAINED}"] = adjusted
        output = {}
        for name, left_out in cases.items():
            reduced = table.replace_rows(
                table.rows[~table.rows["year"].isin(left_out)]
            )
            output[name] = evaluator.Evaluation(
                reduced.rows,
                schemes.FutureYears(),
                specs.list_history_specs(reduced),
            )
        return output

    @staticmethod
    def _compare(
        crop: str, scheme: str, subsets: dict[str, pd.DataFrame]
    ) -> list[dict[str, Any]]:
        """Compare the models without and with climate.

        Args:
            crop: Crop.
            scheme: Name of the scheme.
            subsets: Groups of years from `evaluator.pivot_by_model`,
                by name.

        Returns:
            One row per group of years and pair of models.
        """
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

    @staticmethod
    def _compute_metrics(predictions: pd.DataFrame) -> pd.DataFrame:
        """Compute the metrics of each model.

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
                **metrics.summarize_errors(
                    g["yield_t_ha"].to_numpy(), g["prediction"].to_numpy()
                ),
            }
            for (scheme, crop, model), g in groups
        ])


class HyperparameterSensitivity:
    """Measure what climate adds with two variants of each model."""

    name = "hyperparameter sensitivity"
    tables = ("hyperparameter_sensitivity",)

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluate the variants in future years.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        cases = [
            (crop, table, ridge, lgbm)
            for crop, table in context.tables.items()
            for ridge, lgbm in zip(
                learners.RIDGE_VARIANTS.items(),
                learners.LGBM_VARIANTS.items(),
                strict=True,
            )
        ]
        outputs = evaluator.predict([
            evaluator.Evaluation(
                table.rows,
                schemes.FutureYears(),
                specs.list_history_specs(
                    table,
                    create_ridge=functools.partial(learners.Ridge, alpha),
                    create_lgbm=functools.partial(learners.Lgbm, params),
                ),
            )
            for _, table, (_, alpha), (_, params) in cases
        ])
        rows = []
        for (crop, _, ridge, lgbm), output in zip(cases, outputs, strict=True):
            wide = evaluator.pivot_by_model(output)
            for (variant, _), (without, with_block) in zip(
                (ridge, lgbm), _OVER_HISTORY, strict=True
            ):
                rows.append({
                    "crop": crop,
                    "variant": variant,
                    "without": without,
                    "with_block": with_block,
                    **base.build_contribution_row(wide, without, with_block),
                })
        return {"hyperparameter_sensitivity": pd.DataFrame(rows)}
