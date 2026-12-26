"""Trains models, without repeating a training that was already done."""

from collections.abc import Callable
import hashlib

import numpy as np
import pandas as pd

from src.config import settings
from src.io import prediction_store
from src.io.readers import source_code
from src.modeling.models import base


def fit_and_predict(
    create: Callable[[], base.Model],
    known: pd.DataFrame,
    y: np.ndarray,
    new: pd.DataFrame,
    store: prediction_store.PredictionStore | None = None,
) -> np.ndarray:
    """Trains a model and predicts other rows.

    The predictions of a `base.Repeatable` model are kept. They are used again
    only when everything that decides them is the same: the code of the model
    and what it imports, its settings, the libraries and every value of the
    data.

    Args:
        create: Creates the model.
        known: Features of the training rows.
        y: Their yields in t/ha.
        new: Features of the rows to predict.
        store: Where the predictions are kept; by default, in the folder of the
            project.

    Returns:
        Predictions of `new`.
    """
    model = create()
    if not isinstance(model, base.Repeatable):
        model.fit(known, y)
        return model.predict(new)
    store = store or prediction_store.PredictionStore(
        settings.default_paths().predictions
    )
    key = _key(model, known, y, new)
    predicted = store.read(key)
    if predicted is None:
        model.fit(known, y)
        predicted = model.predict(new)
        store.write(key, predicted)
    return predicted


def _key(
    model: base.Repeatable,
    known: pd.DataFrame,
    y: np.ndarray,
    new: pd.DataFrame,
) -> str:
    """Summarizes everything that decides some predictions.

    Args:
        model: Model, before its training.
        known: Features of the training rows.
        y: Their yields.
        new: Features of the rows to predict.

    Returns:
        Hexadecimal digest.
    """
    kind = type(model)
    digest = hashlib.sha256()
    for text in (
        source_code.libraries(),
        source_code.fingerprint(kind.__module__, __name__),
        kind.__qualname__,
        model.description(),
        repr(list(known.columns)),
        repr(list(new.columns)),
    ):
        digest.update(f"{text}\n".encode())
    for values in (
        known.to_numpy(float),
        np.asarray(y, float),
        new.to_numpy(float),
    ):
        digest.update(repr(values.shape).encode())
        digest.update(values.tobytes())
    return digest.hexdigest()
