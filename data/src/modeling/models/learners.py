"""Ridge and LightGBM.

The hyperparameters were set before looking at any test result. The two variants of each
model are only used in the sensitivity analysis.
"""

import dataclasses

import lightgbm
import numpy as np
import pandas as pd
from sklearn import impute
from sklearn import linear_model
from sklearn import pipeline
from sklearn import preprocessing

from src.config import settings


@dataclasses.dataclass(frozen=True)
class LgbmParams:
    trees: int = 300
    leaves: int = 15
    min_leaf_samples: int = 40


RIDGE_ALPHA = 10.0
RIDGE_VARIANTS = {"less regularized": 1.0, "more regularized": 300.0}
LGBM_VARIANTS = {
    "simpler": LgbmParams(trees=150, leaves=7, min_leaf_samples=80),
    "more complex": LgbmParams(trees=600, leaves=31, min_leaf_samples=20),
}


class Ridge:
    """Ridge regression with median imputation and standardized features."""

    def __init__(self, alpha: float = RIDGE_ALPHA):
        self._pipeline = pipeline.make_pipeline(
            impute.SimpleImputer(strategy="median", keep_empty_features=True),
            preprocessing.StandardScaler(),
            linear_model.Ridge(alpha=alpha),
        )

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        self._pipeline.fit(x.to_numpy(float), y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return self._pipeline.predict(x.to_numpy(float))


class Lgbm:
    """Deterministic LightGBM: one thread per model; parallelism happens outside."""

    def __init__(self, params: LgbmParams = LgbmParams()):
        self._model = lightgbm.LGBMRegressor(
            n_estimators=params.trees, num_leaves=params.leaves,
            min_child_samples=params.min_leaf_samples, learning_rate=0.03, subsample=0.8,
            subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0,
            random_state=settings.SEED, n_jobs=1, deterministic=True, force_row_wise=True,
            verbosity=-1,
        )

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        self._model.fit(x.to_numpy(float), y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return self._model.predict(x.to_numpy(float))
