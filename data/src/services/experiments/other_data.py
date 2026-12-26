"""Answer question 2: which other open data help beyond the history?"""

from collections.abc import Callable

import pandas as pd

from src.config import settings
from src.config import units
from src.io.schemas import modeling
from src.modeling.evaluation import evaluator
from src.modeling.evaluation import schemes
from src.modeling.models import base as model_base
from src.modeling.models import baselines
from src.modeling.models import learners
from src.services.experiments import base
from src.transforms.eva import national
from src.transforms.features import modeling_table as blocks

_BLOCK_NAMES = {
    blocks.ENSO: "ENSO (ONI)",
    blocks.CHIRPS: "CHIRPS rainfall",
    blocks.SUITABILITY: "UPRA suitability",
    blocks.SOILS: "Agrosavia soils",
    blocks.CREDIT: "FINAGRO credit",
    blocks.PRICES: "prices",
    blocks.TECHNOLOGY: "coffee plantation technology",
    blocks.CLIMATOLOGY: "mean climate of the site",
}
_LEARNERS = {"ridge": learners.Ridge, "lgbm": learners.Lgbm}
_WITHOUT = "history"
RULE = "rule"


class OtherOpenData:
    """Add each block to the history, separately, in future years."""

    name = "other open data"
    tables = ("other_data",)

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Measure the change that each block brings.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        cases = [
            (crop, model, self._list_models(table, create))
            for crop, table in context.tables.items()
            for model, create in _LEARNERS.items()
        ]
        outputs = evaluator.predict([
            evaluator.Evaluation(
                context.tables[crop].rows, schemes.FutureYears(), models
            )
            for crop, _, models in cases
        ])
        rows = []
        for (crop, model, models), output in zip(cases, outputs, strict=True):
            subsets = base.split_by_years(
                evaluator.pivot_by_model(output), context.adjusted_years[crop]
            )
            rows += [
                {
                    "crop": crop,
                    "subset": subset,
                    "model": model,
                    "block": spec.name,
                    **base.build_contribution_row(part, _WITHOUT, spec.name),
                }
                for subset, part in subsets.items()
                for spec in models[1:]
            ]
        return {"other_data": pd.DataFrame(rows)}

    @staticmethod
    def _list_models(
        table: modeling.ModelingTable, create: Callable[[], model_base.Model]
    ) -> list[model_base.ModelSpec]:
        """List the model with the history and one more per block.

        Args:
            table: Modeling table.
            create: Creates the model.

        Returns:
            The models.
        """
        return [
            model_base.ModelSpec(
                _WITHOUT, create, table.join_columns(blocks.HISTORY)
            )
        ] + [
            model_base.ModelSpec(
                name, create, table.join_columns(blocks.HISTORY, key)
            )
            for key, name in _BLOCK_NAMES.items()
            if key in table.blocks
        ]


FEDERATION_FULL_YEAR = "+ full-year Federation production"
_FEDERATION_PARTIAL = "+ January-September Federation production"
_CLIMATE = "+ climate"
# Know the production until this month of the year.
_LAST_MONTHS = {"full": units.MONTHS_PER_YEAR, "partial": 9}
_FEDERATION_AND_CLIMATE = "+ full-year Federation production and climate"
# Start in the first year in which the EVA total matches the Federation's.
_FIRST_MATCHING_YEAR = 2013


class NationalProduction:
    """Correct the municipal yield with the national coffee production."""

    name = "Federation production"
    tables = ("federation_contribution",)

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Measure the change that the national production brings.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        table = context.tables[settings.COFFEE]
        rows = table.rows.copy()
        for suffix, month in _LAST_MONTHS.items():
            change = national.estimate_change(
                context.eva_national_t,
                context.federation_monthly_t,
                _FIRST_MATCHING_YEAR,
                month,
            )
            rows[f"change_{suffix}"] = rows["year"].map(change)
            rows[f"lag1_{suffix}"] = rows["lag1"] * rows[f"change_{suffix}"]
        scheme = schemes.FutureYears(first=_FIRST_MATCHING_YEAR + 1)
        models = self._list_models(table)
        predictions = evaluator.predict([
            evaluator.Evaluation(rows, scheme, specs)
            for specs in models.values()
        ])
        output = []
        for (model, specs), predicted in zip(
            models.items(), predictions, strict=True
        ):
            subsets = self._split_by_years(
                evaluator.pivot_by_model(predicted),
                context.adjusted_years[settings.COFFEE],
            )
            for subset, part in subsets.items():
                output += [
                    {
                        "subset": subset,
                        "model": model,
                        "block": spec.name,
                        **base.build_contribution_row(
                            part, _WITHOUT, spec.name
                        ),
                    }
                    for spec in specs[1:]
                ]
        return {"federation_contribution": pd.DataFrame(output)}

    @staticmethod
    def _split_by_years(
        wide: pd.DataFrame, adjusted: tuple[int, ...]
    ) -> dict[str, pd.DataFrame]:
        """Cut the predictions by groups of years, naming the whole period.

        Args:
            wide: Result of `evaluator.pivot_by_model`.
            adjusted: Years with a uniform adjustment.

        Returns:
            Rows of each group, by name.
        """
        subsets = base.split_by_years(wide, adjusted)
        year = wide.index.get_level_values("year")
        everything = subsets.pop(base.ALL)
        return {**subsets, f"{base.ALL} {year.min()}-{year.max()}": everything}

    @staticmethod
    def _list_models(
        table: modeling.ModelingTable,
    ) -> dict[str, list[model_base.ModelSpec]]:
        """List the models to compare.

        The first of each group is the reference.

        Args:
            table: Modeling table.

        Returns:
            Models, by type.
        """

        def describe_rule(name: str, column: str) -> model_base.ModelSpec:
            """Describe a rule that repeats a column.

            Args:
                name: Name of the rule.
                column: Column to repeat.

            Returns:
                The model.
            """
            return model_base.ModelSpec(
                name, lambda: baselines.ColumnBaseline(column), (column,)
            )

        history = table.join_columns(blocks.HISTORY)
        climate = table.join_columns(blocks.CLIMATE)
        full, partial = (
            ("change_full", "lag1_full"),
            ("change_partial", "lag1_partial"),
        )
        models = {
            RULE: [
                describe_rule(_WITHOUT, "lag1"),
                describe_rule(FEDERATION_FULL_YEAR, "lag1_full"),
                describe_rule(_FEDERATION_PARTIAL, "lag1_partial"),
            ]
        }
        for name, create in _LEARNERS.items():
            models[name] = [
                model_base.ModelSpec(_WITHOUT, create, history),
                model_base.ModelSpec(
                    FEDERATION_FULL_YEAR, create, history + full
                ),
                model_base.ModelSpec(
                    _FEDERATION_PARTIAL, create, history + partial
                ),
                model_base.ModelSpec(_CLIMATE, create, history + climate),
                model_base.ModelSpec(
                    _FEDERATION_AND_CLIMATE, create, history + full + climate
                ),
            ]
        return models
