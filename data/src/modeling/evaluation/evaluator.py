"""Fits and evaluates models over the splits of a scheme."""

from collections.abc import Sequence

import joblib
import numpy as np
import pandas as pd

from src.config import settings
from src.modeling.evaluation import schemes
from src.modeling.models import base


def _fit_and_predict(
    spec: base.ModelSpec, rows: pd.DataFrame, split: schemes.Split
) -> pd.DataFrame:
    train, test = split
    columns = list(spec.columns)
    model = spec.create()
    model.fit(rows.iloc[train][columns], rows["yield_t_ha"].to_numpy()[train])
    output = rows.iloc[test][["crop", "code", "year", "yield_t_ha", "lag1"]].copy()
    output["model"] = spec.name
    output["prediction"] = model.predict(rows.iloc[test][columns])
    return output


def predict(
    rows: pd.DataFrame, scheme: schemes.Scheme, specs: Sequence[base.ModelSpec]
) -> pd.DataFrame:
    """Out-of-sample predictions of each model, on the same rows.

    Raises:
        ValueError: If any model leaves rows without a prediction.
    """
    splits = list(scheme.splits(rows))
    parts = joblib.Parallel(n_jobs=settings.WORKERS)(
        joblib.delayed(_fit_and_predict)(spec, rows, split)
        for spec in specs for split in splits)
    output = pd.concat(parts, ignore_index=True)
    if not np.isfinite(output["prediction"]).all():
        raise ValueError("Some models have missing predictions")
    return output


def by_model(predictions: pd.DataFrame) -> pd.DataFrame:
    """Turns predictions into one column per model, indexed by code and year."""
    keys = ["code", "year"]
    wide = predictions.pivot(index=keys, columns="model", values="prediction")
    wide["actual"] = predictions.drop_duplicates(keys).set_index(keys)["yield_t_ha"]
    return wide
