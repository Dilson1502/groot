"""Question 3: does location help to choose where to sow?"""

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
from src.transforms.location.relative_yield import ALL, NEW, OLD

# "old -> new" is the decisive test: it decides with what was known and checks what
# happened later.
_COMBINATIONS = ((ALL, ALL), (OLD, OLD), (NEW, NEW), (OLD, NEW))
_NATIONAL_MEAN = "baseline: national mean"
HELD_OUT_MUNICIPALITY = "held-out municipality"
HELD_OUT_DEPARTMENT = "held-out department"
KNOWN_MUNICIPALITY = "known municipality"
NEAREST = "neighbors (10 nearest)"
_ITSELF = "the municipality itself, earlier"


def _models(site_columns: tuple[str, ...]) -> list[model_base.ModelSpec]:
    location, spec = blocks.LOCATION_COLUMNS, model_base.ModelSpec
    return [
        spec(_NATIONAL_MEAN, baselines.TrainingMean, location),
        spec(NEAREST, neighbors.NearestNeighbors, location),
        spec("ridge: coordinates and elevation", learners.Ridge, location),
        spec("lgbm: coordinates and elevation", learners.Lgbm, location),
        spec("lgbm: coordinates, elevation, suitability and mean climate", learners.Lgbm,
             location + site_columns),
    ]


def _out_of_sample(
    spec: model_base.ModelSpec, x: pd.DataFrame, y: np.ndarray, splits: list[schemes.Split]
) -> np.ndarray:
    """Predicts each municipality with a model that did not see it in training."""
    inputs, predicted = x[list(spec.columns)], np.full(len(x), np.nan)
    for train, test in splits:
        train = train[np.isfinite(y[train])]
        model = spec.create()
        model.fit(inputs.iloc[train], y[train])
        predicted[test] = model.predict(inputs.iloc[test])
    return predicted


class LocationValidation:
    """Predicts the long-term relative yield in unseen places."""

    name = "location"
    tables = ("location_validation",)

    def run(self, context: modeling.ExperimentContext) -> dict[str, pd.DataFrame]:
        relative = relative_yield.relative_yield(context.valid)
        rows = []
        for crop in context.tables:
            sites, columns = self._sites(context, crop)
            for trained_on, evaluated_on in _COMBINATIONS:
                known = relative_yield.municipal_mean(relative, crop, trained_on)
                actual = relative_yield.municipal_mean(relative, crop, evaluated_on)
                keys = {"crop": crop, "trained_on": trained_on, "evaluated_on": evaluated_on}
                rows += self._evaluate(keys, known, actual, sites, columns)
        return {"location_validation": pd.DataFrame(rows)}

    @staticmethod
    def _sites(
        context: modeling.ExperimentContext, crop: str
    ) -> tuple[pd.DataFrame, tuple[str, ...]]:
        """Fixed attributes of each municipality, and the names of the optional ones."""
        sites = context.municipalities.set_index("code")[list(blocks.LOCATION_COLUMNS)]
        table = context.tables[crop]
        levels = list(table.blocks[blocks.CLIMATOLOGY])
        climate = table.rows.drop_duplicates("code").set_index("code")[levels]
        suitability = context.suitability[crop]
        return sites.join(suitability).join(climate), (*suitability.columns, *levels)

    @staticmethod
    def _evaluate(
        keys: dict, known: pd.Series, actual: pd.Series, sites: pd.DataFrame,
        columns: tuple[str, ...],
    ) -> list[dict]:
        codes = np.sort(known.index.union(actual.index))
        rows = pd.DataFrame({"code": codes})
        department = rows["code"].str[:2].to_numpy()
        x = sites.reindex(codes).reset_index(drop=True)
        y_known, y_actual = (s.reindex(codes).to_numpy() for s in (known, actual))
        observed = np.isfinite(y_actual)
        models = _models(columns)
        output = []
        for name, scheme in (
            (HELD_OUT_MUNICIPALITY, schemes.NewGroups(5, parts=10)),
            (HELD_OUT_DEPARTMENT, schemes.NewGroups(2, parts=None)),
        ):
            splits = list(scheme.splits(rows))
            predictions = joblib.Parallel(n_jobs=settings.WORKERS)(
                joblib.delayed(_out_of_sample)(m, x, y_known, splits) for m in models)
            for spec, predicted in zip(models, predictions):
                output.append({
                    **keys, "scheme": name, "model": spec.name,
                    **metrics.ranking_summary(
                        y_actual[observed], predicted[observed], department[observed],
                        ranks=spec.name != _NATIONAL_MEAN)})
        if keys["trained_on"] != keys["evaluated_on"]:
            # Upper reference: how much the municipality's own past says.
            both = np.isfinite(y_known) & observed
            output.append({
                **keys, "scheme": KNOWN_MUNICIPALITY, "model": _ITSELF,
                **metrics.ranking_summary(y_actual[both], y_known[both], department[both])})
        return output
