"""Answer question 3: does location help to choose where to sow?"""

from collections.abc import Iterator
import dataclasses
from typing import Any

import numpy as np
import pandas as pd

from src.config import units
from src.io.schemas import modeling
from src.modeling import parallel
from src.modeling import training
from src.modeling.evaluation import metrics
from src.modeling.evaluation import schemes
from src.modeling.models import base as model_base
from src.modeling.models import baselines
from src.modeling.models import learners
from src.modeling.models import neighbors
from src.transforms.features import modeling_table as blocks
from src.transforms.location import relative_yield

# Test "old -> new" too, which is decisive: it decides with what was known and
# checks what happened later.
_COMBINATIONS = (
    (relative_yield.ALL, relative_yield.ALL),
    (relative_yield.OLD, relative_yield.OLD),
    (relative_yield.NEW, relative_yield.NEW),
    (relative_yield.OLD, relative_yield.NEW),
)
_MUNICIPALITY_PARTS = 10
_NATIONAL_MEAN = "baseline: national mean"
HELD_OUT_MUNICIPALITY = "held-out municipality"
HELD_OUT_DEPARTMENT = "held-out department"
KNOWN_MUNICIPALITY = "known municipality"
NEAREST = f"neighbors ({neighbors.NEIGHBORS} nearest)"
_ITSELF = "the municipality itself, earlier"


def _list_models(site_columns: tuple[str, ...]) -> list[model_base.ModelSpec]:
    """List the models that know where a municipality is.

    Args:
        site_columns: Names of the optional attributes of the site.

    Returns:
        The models.
    """
    location, spec = blocks.LOCATION_COLUMNS, model_base.ModelSpec
    return [
        spec(_NATIONAL_MEAN, baselines.TrainingMean, location),
        spec(NEAREST, neighbors.NearestNeighbors, location),
        spec("ridge: coordinates and elevation", learners.Ridge, location),
        spec("lgbm: coordinates and elevation", learners.Lgbm, location),
        spec(
            "lgbm: coordinates, elevation, suitability and mean climate",
            learners.Lgbm,
            location + site_columns,
        ),
    ]


@dataclasses.dataclass(frozen=True)
class _Combination:
    """Hold what is needed to evaluate a training and a test period.

    Attributes:
        keys: Columns that identify the combination.
        x: Attributes of each municipality.
        known: Mean relative yield used in training, missing where unknown.
        actual: Mean relative yield to predict, missing where unknown.
        department: Department of each municipality.
        models: Models.
        splits: Positions of the training and test rows, by name of the scheme.
    """

    keys: dict[str, str]
    x: pd.DataFrame
    known: np.ndarray
    actual: np.ndarray
    department: np.ndarray
    models: list[model_base.ModelSpec]
    splits: dict[str, list[schemes.Split]]


def _fit_and_predict(
    spec: model_base.ModelSpec,
    x: pd.DataFrame,
    y: np.ndarray,
    split: schemes.Split,
) -> np.ndarray:
    """Predict some municipalities with a model that did not train with them.

    Args:
        spec: Model.
        x: Attributes of each municipality.
        y: Mean relative yield, missing where it is unknown.
        split: Positions of the training and test rows.

    Returns:
        Predictions of the test rows.
    """
    train, test = split
    inputs, known = x[list(spec.columns)], train[np.isfinite(y[train])]
    return training.fit_and_predict(
        spec.create, inputs.iloc[known], y[known], inputs.iloc[test]
    )


class LocationValidation:
    """Predict the long-term relative yield in unseen places."""

    name = "location"
    tables = ("location_validation",)

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluate each combination of training and test periods.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        relative = relative_yield.compute_relative_yield(context.valid)
        combinations = []
        for crop in context.tables:
            sites, columns = self._gather_sites(context, crop)
            for trained_on, evaluated_on in _COMBINATIONS:
                known = relative_yield.average_by_municipality(
                    relative, crop, trained_on
                )
                actual = relative_yield.average_by_municipality(
                    relative, crop, evaluated_on
                )
                keys = {
                    "crop": crop,
                    "trained_on": trained_on,
                    "evaluated_on": evaluated_on,
                }
                combinations.append(
                    self._combine(keys, known, actual, sites, columns)
                )
        parts = iter(
            parallel.run_calls(
                _fit_and_predict,
                (
                    (spec, c.x, c.known, split)
                    for c in combinations
                    for splits in c.splits.values()
                    for spec in c.models
                    for split in splits
                ),
            )
        )
        rows = [row for c in combinations for row in self._evaluate(c, parts)]
        return {"location_validation": pd.DataFrame(rows)}

    @staticmethod
    def _gather_sites(
        context: modeling.ExperimentContext, crop: str
    ) -> tuple[pd.DataFrame, tuple[str, ...]]:
        """Gather the fixed attributes of each municipality.

        Args:
            context: Prepared data.
            crop: Crop.

        Returns:
            Table indexed by code, and the names of the optional attributes.
        """
        sites = context.municipalities.set_index("code")[
            list(blocks.LOCATION_COLUMNS)
        ]
        table = context.tables[crop]
        levels = list(table.blocks[blocks.CLIMATOLOGY])
        climate = table.rows.drop_duplicates("code").set_index("code")[levels]
        suitability = context.suitability[crop]
        return sites.join(suitability).join(climate), (
            *suitability.columns,
            *levels,
        )

    @staticmethod
    def _combine(
        keys: dict[str, str],
        known: pd.Series,
        actual: pd.Series,
        sites: pd.DataFrame,
        columns: tuple[str, ...],
    ) -> _Combination:
        """Gather what is needed to evaluate a combination.

        Args:
            keys: Columns that identify the combination.
            known: Mean relative yield used in training, by code.
            actual: Mean relative yield to predict, by code.
            sites: Attributes of each municipality.
            columns: Names of the optional attributes.

        Returns:
            The combination, with both ways of leaving places out.
        """
        codes = np.sort(known.index.union(actual.index))
        rows = pd.DataFrame({"code": codes})
        return _Combination(
            keys,
            sites.reindex(codes).reset_index(drop=True),
            known.reindex(codes).to_numpy(),
            actual.reindex(codes).to_numpy(),
            rows["code"].str[: units.DEPARTMENT_DIGITS].to_numpy(),
            _list_models(columns),
            {
                name: list(scheme.generate_splits(rows))
                for name, scheme in (
                    (
                        HELD_OUT_MUNICIPALITY,
                        schemes.NewGroups(
                            units.MUNICIPALITY_DIGITS, parts=_MUNICIPALITY_PARTS
                        ),
                    ),
                    (
                        HELD_OUT_DEPARTMENT,
                        schemes.NewGroups(units.DEPARTMENT_DIGITS, parts=None),
                    ),
                )
            },
        )

    @staticmethod
    def _evaluate(
        combination: _Combination, parts: Iterator[np.ndarray]
    ) -> list[dict[str, Any]]:
        """Measure every model with both ways of leaving places out.

        Args:
            combination: Combination to evaluate.
            parts: Predictions of each split, by scheme and model. Only the ones
                of this combination are taken.

        Returns:
            One row per scheme and model.
        """
        keys, department = combination.keys, combination.department
        y_known, y_actual = combination.known, combination.actual
        observed = np.isfinite(y_actual)
        output = []
        for name, splits in combination.splits.items():
            for spec in combination.models:
                predicted = np.full(len(y_actual), np.nan)
                for _, test in splits:
                    predicted[test] = next(parts)
                output.append({
                    **keys,
                    "scheme": name,
                    "model": spec.name,
                    **metrics.summarize_ranking(
                        y_actual[observed],
                        predicted[observed],
                        department[observed],
                        ranks=spec.name != _NATIONAL_MEAN,
                    ),
                })
        if keys["trained_on"] != keys["evaluated_on"]:
            # Add an upper reference: how much the municipality's own past says.
            both = np.isfinite(y_known) & observed
            output.append({
                **keys,
                "scheme": KNOWN_MUNICIPALITY,
                "model": _ITSELF,
                **metrics.summarize_ranking(
                    y_actual[both], y_known[both], department[both]
                ),
            })
        return output
