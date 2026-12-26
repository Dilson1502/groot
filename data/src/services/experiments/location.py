"""Question 3: does location help to choose where to sow?"""

from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling.evaluation import metrics
from src.modeling.evaluation import schemes
from src.modeling.models import base as model_base
from src.modeling.models import baselines
from src.modeling.models import learners
from src.modeling.models import neighbors
from src.transforms.features import modeling_table as blocks
from src.transforms.location import relative_yield

# "old -> new" is the decisive test: it decides with what was known and checks
# what happened later.
_COMBINATIONS = (
    (relative_yield.ALL, relative_yield.ALL),
    (relative_yield.OLD, relative_yield.OLD),
    (relative_yield.NEW, relative_yield.NEW),
    (relative_yield.OLD, relative_yield.NEW),
)
_NATIONAL_MEAN = "baseline: national mean"
HELD_OUT_MUNICIPALITY = "held-out municipality"
HELD_OUT_DEPARTMENT = "held-out department"
KNOWN_MUNICIPALITY = "known municipality"
NEAREST = "neighbors (10 nearest)"
_ITSELF = "the municipality itself, earlier"


def _models(site_columns: tuple[str, ...]) -> list[model_base.ModelSpec]:
    """Lists the models that know where a municipality is.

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


def _out_of_sample(
    spec: model_base.ModelSpec,
    x: pd.DataFrame,
    y: np.ndarray,
    splits: list[schemes.Split],
) -> np.ndarray:
    """Predicts each municipality with a model that did not train with it.

    Args:
        spec: Model.
        x: Attributes of each municipality.
        y: Mean relative yield, missing where it is unknown.
        splits: Positions of the training and test rows.

    Returns:
        One prediction per municipality.
    """
    inputs, predicted = x[list(spec.columns)], np.full(len(x), np.nan)
    for train, test in splits:
        known = train[np.isfinite(y[train])]
        model = spec.create()
        model.fit(inputs.iloc[known], y[known])
        predicted[test] = model.predict(inputs.iloc[test])
    return predicted


class LocationValidation:
    """Predicts the long-term relative yield in unseen places."""

    name = "location"
    tables = ("location_validation",)

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluates each combination of training and test periods.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        relative = relative_yield.compute_relative_yield(context.valid)
        rows = []
        for crop in context.tables:
            sites, columns = self._sites(context, crop)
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
                rows += self._evaluate(keys, known, actual, sites, columns)
        return {"location_validation": pd.DataFrame(rows)}

    @staticmethod
    def _sites(
        context: modeling.ExperimentContext, crop: str
    ) -> tuple[pd.DataFrame, tuple[str, ...]]:
        """Gathers the fixed attributes of each municipality.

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
    def _evaluate(
        keys: dict[str, str],
        known: pd.Series,
        actual: pd.Series,
        sites: pd.DataFrame,
        columns: tuple[str, ...],
    ) -> list[dict[str, Any]]:
        """Evaluates every model with both ways of leaving places out.

        Args:
            keys: Columns that identify the combination.
            known: Mean relative yield used in training, by code.
            actual: Mean relative yield to predict, by code.
            sites: Attributes of each municipality.
            columns: Names of the optional attributes.

        Returns:
            One row per scheme and model.
        """
        codes = np.sort(known.index.union(actual.index))
        rows = pd.DataFrame({"code": codes})
        department = rows["code"].str[:2].to_numpy()
        x = sites.reindex(codes).reset_index(drop=True)
        y_known, y_actual = (
            s.reindex(codes).to_numpy() for s in (known, actual)
        )
        observed = np.isfinite(y_actual)
        models = _models(columns)
        output = []
        for name, scheme in (
            (HELD_OUT_MUNICIPALITY, schemes.NewGroups(5, parts=10)),
            (HELD_OUT_DEPARTMENT, schemes.NewGroups(2, parts=None)),
        ):
            splits = list(scheme.generate_splits(rows))
            predictions = joblib.Parallel(n_jobs=settings.WORKERS)(
                joblib.delayed(_out_of_sample)(m, x, y_known, splits)
                for m in models
            )
            for spec, predicted in zip(models, predictions, strict=True):
                output.append({
                    **keys,
                    "scheme": name,
                    "model": spec.name,
                    **metrics.ranking_summary(
                        y_actual[observed],
                        predicted[observed],
                        department[observed],
                        ranks=spec.name != _NATIONAL_MEAN,
                    ),
                })
        if keys["trained_on"] != keys["evaluated_on"]:
            # Upper reference: how much the municipality's own past says.
            both = np.isfinite(y_known) & observed
            output.append({
                **keys,
                "scheme": KNOWN_MUNICIPALITY,
                "model": _ITSELF,
                **metrics.ranking_summary(
                    y_actual[both], y_known[both], department[both]
                ),
            })
        return output
