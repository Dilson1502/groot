"""Test that a training is only skipped when nothing has changed."""

from collections.abc import Callable
import functools
import pathlib

import numpy as np
import pandas as pd
import pytest

from src.io import prediction_store
from src.io.readers import source_code
from src.modeling import training
from src.modeling.models import base
from src.modeling.models import baselines
from src.modeling.models import learners
from src.modeling.models import quantiles

_SMALL = learners.LgbmParams(trees=5)
_CREATE = functools.partial(learners.Lgbm, _SMALL)


@pytest.fixture(name="store")
def _store(tmp_path: pathlib.Path) -> prediction_store.PredictionStore:
    """Create a store in the folder of the test.

    Args:
        tmp_path: Folder of the test.

    Returns:
        The store, without predictions.
    """
    return prediction_store.PredictionStore(tmp_path / "predictions")


def _build_data() -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame]:
    """Build random data with one missing value.

    Returns:
        Features and yields to train with, and features to predict.
    """
    rng = np.random.default_rng(1)
    x = pd.DataFrame(rng.normal(size=(300, 3)), columns=["a", "b", "c"])
    x.iloc[0, 0] = np.nan
    return x, x["b"].to_numpy() + rng.normal(size=300), x.head(20)


def _count_saved(folder: pathlib.Path) -> int:
    """Count the predictions that were kept.

    Args:
        folder: Folder of the test.

    Returns:
        Number of files.
    """
    return len(list((folder / "predictions").glob("*")))


def test_the_kept_predictions_are_the_ones_of_the_model(
    store: prediction_store.PredictionStore, tmp_path: pathlib.Path
) -> None:
    x, y, new = _build_data()
    model = _CREATE()
    model.fit(x, y)
    for _ in range(2):
        predicted = training.fit_and_predict(_CREATE, x, y, new, store)
        np.testing.assert_array_equal(predicted, model.predict(new))
    assert _count_saved(tmp_path) == 1


def test_any_change_trains_again(
    store: prediction_store.PredictionStore, tmp_path: pathlib.Path
) -> None:
    x, y, new = _build_data()
    other_x, other_y = x.copy(), y.copy()
    other_x.loc[5, "b"] = np.nextafter(x["b"].to_numpy()[5], 9)
    other_y[5] += 1e-12
    calls: list[
        tuple[Callable[[], base.Model], pd.DataFrame, np.ndarray, pd.DataFrame]
    ] = [
        (_CREATE, x, y, new),
        (_CREATE, other_x, y, new),
        (_CREATE, x, other_y, new),
        (_CREATE, x, y, new.head(10)),
        (_CREATE, x.rename(columns={"a": "z"}), y, new),
        (functools.partial(learners.Lgbm, _SMALL, 0.5), x, y, new),
        (functools.partial(learners.Lgbm, _SMALL, 0.9), x, y, new),
        (learners.Lgbm, x, y, new),
        (quantiles.LgbmQuantiles, x, y, new),
    ]
    for create, known, target, unseen in calls:
        training.fit_and_predict(create, known, target, unseen, store)
    assert _count_saved(tmp_path) == len(calls)


def test_another_code_or_library_trains_again(
    store: prediction_store.PredictionStore,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    x, y, new = _build_data()
    training.fit_and_predict(_CREATE, x, y, new, store)
    for name in ("compute_fingerprint", "summarize_libraries"):
        monkeypatch.setattr(source_code, name, lambda *_: "other")
        training.fit_and_predict(_CREATE, x, y, new, store)
    assert _count_saved(tmp_path) == 3


def test_an_unreadable_file_trains_again(
    store: prediction_store.PredictionStore, tmp_path: pathlib.Path
) -> None:
    x, y, new = _build_data()
    expected = training.fit_and_predict(_CREATE, x, y, new, store)
    (file,) = (tmp_path / "predictions").iterdir()
    file.write_bytes(file.read_bytes()[:40])
    again = training.fit_and_predict(_CREATE, x, y, new, store)
    np.testing.assert_array_equal(again, expected)


def test_fast_models_are_not_kept(
    store: prediction_store.PredictionStore, tmp_path: pathlib.Path
) -> None:
    x, y, new = _build_data()
    training.fit_and_predict(baselines.TrainingMean, x, y, new, store)
    assert _count_saved(tmp_path) == 0


def test_only_unused_predictions_are_deleted(
    store: prediction_store.PredictionStore,
) -> None:
    store.write("a", np.ones(2))
    assert store.delete_unused(1) == 0
    assert store.delete_unused(0) == 1
    assert store.read("a") is None
