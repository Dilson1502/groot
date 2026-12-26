"""Fit and evaluate models over the splits of a scheme."""

from collections.abc import Sequence
import dataclasses
import itertools

import numpy as np
import pandas as pd

from src.modeling import parallel
from src.modeling import training
from src.modeling.evaluation import schemes
from src.modeling.models import base


@dataclasses.dataclass(frozen=True)
class Evaluation:
    """Describe the models to evaluate on the same rows.

    Attributes:
        rows: Rows of the modeling table.
        scheme: Validation scheme.
        specs: Models.
    """

    rows: pd.DataFrame
    scheme: schemes.Scheme
    specs: Sequence[base.ModelSpec]


def _fit_and_predict(
    spec: base.ModelSpec, rows: pd.DataFrame, split: schemes.Split
) -> pd.DataFrame:
    """Fit one model and predict one split.

    Args:
        spec: Model.
        rows: Rows of the modeling table.
        split: Positions of the training and test rows.

    Returns:
        Predictions of the test rows.
    """
    train, test = split
    columns = list(spec.columns)
    predicted = training.fit_and_predict(
        spec.create,
        rows.iloc[train][columns],
        rows["yield_t_ha"].to_numpy()[train],
        rows.iloc[test][columns],
    )
    output = rows.iloc[test][
        ["crop", "code", "year", "yield_t_ha", "lag1"]
    ].copy()
    output["model"] = spec.name
    output["prediction"] = predicted
    return output


def predict(evaluations: Sequence[Evaluation]) -> list[pd.DataFrame]:
    """Predict out of sample with each model.

    Args:
        evaluations: What to evaluate. Together they take less time than one by
            one.

    Returns:
        One table per evaluation, with one row per prediction.

    Raises:
        ValueError: If any model leaves rows without a prediction.
    """
    calls = [
        [
            (spec, evaluation.rows, split)
            for spec in evaluation.specs
            for split in evaluation.scheme.generate_splits(evaluation.rows)
        ]
        for evaluation in evaluations
    ]
    parts = iter(
        parallel.run_calls(
            _fit_and_predict, itertools.chain.from_iterable(calls)
        )
    )
    outputs = [
        pd.concat(itertools.islice(parts, len(group)), ignore_index=True)
        for group in calls
    ]
    if not all(np.isfinite(o["prediction"]).all() for o in outputs):
        raise ValueError("Some models have missing predictions")
    return outputs


def pivot_by_model(predictions: pd.DataFrame) -> pd.DataFrame:
    """Turn predictions into one column per model.

    Args:
        predictions: Result of `predict`.

    Returns:
        Table indexed by code and year, also with the actual yield.
    """
    keys = ["code", "year"]
    wide = predictions.pivot(index=keys, columns="model", values="prediction")
    wide["actual"] = predictions.drop_duplicates(keys).set_index(keys)[
        "yield_t_ha"
    ]
    return wide
