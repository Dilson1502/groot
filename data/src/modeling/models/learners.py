"""Configure ridge and LightGBM.

The hyperparameters were set before looking at any test result. The two variants
of each model are only used in the sensitivity analysis.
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
    """Hold the hyperparameters of LightGBM that the variants change.

    Attributes:
        trees: Number of trees.
        leaves: Leaves of each tree.
        min_leaf_samples: Fewest training rows in a leaf.
    """

    trees: int = 300
    leaves: int = 15
    min_leaf_samples: int = 40


# Share these settings between the variants of LightGBM.
_LEARNING_RATE = 0.03
_ROW_SHARE = 0.8
_COLUMN_SHARE = 0.8
_L2_PENALTY = 5.0
_DEFAULT_QUANTILE = 0.9

RIDGE_ALPHA = 10.0
RIDGE_VARIANTS = {"less regularized": 1.0, "more regularized": 300.0}
LGBM_VARIANTS = {
    "simpler": LgbmParams(trees=150, leaves=7, min_leaf_samples=80),
    "more complex": LgbmParams(trees=600, leaves=31, min_leaf_samples=20),
}


class Ridge:
    """Fit a ridge regression with imputed and standardized features."""

    def __init__(self, alpha: float = RIDGE_ALPHA) -> None:
        """Create the model.

        Args:
            alpha: Strength of the regularization.
        """
        self._pipeline = pipeline.make_pipeline(
            impute.SimpleImputer(strategy="median", keep_empty_features=True),
            preprocessing.StandardScaler(),
            linear_model.Ridge(alpha=alpha),
        )

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimate the coefficients.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        self._pipeline.fit(x.to_numpy(float), y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predict yields.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One yield in t/ha per row.
        """
        return self._pipeline.predict(x.to_numpy(float))


class Lgbm:
    """Fit a deterministic LightGBM, with one thread per model."""

    def __init__(
        self,
        params: LgbmParams = LgbmParams(),
        quantile: float | None = None,
    ) -> None:
        """Create the model.

        Args:
            params: Hyperparameters.
            quantile: Quantile to predict, or None for the mean.
        """
        self._model = lightgbm.LGBMRegressor(
            n_estimators=params.trees,
            num_leaves=params.leaves,
            min_child_samples=params.min_leaf_samples,
            learning_rate=_LEARNING_RATE,
            subsample=_ROW_SHARE,
            subsample_freq=1,
            colsample_bytree=_COLUMN_SHARE,
            reg_lambda=_L2_PENALTY,
            random_state=settings.SEED,
            n_jobs=1,
            deterministic=True,
            force_row_wise=True,
            verbosity=-1,
            objective=None if quantile is None else "quantile",
            # Give the default without a quantile: only that objective reads it.
            alpha=_DEFAULT_QUANTILE if quantile is None else quantile,
        )

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Train the trees.

        Args:
            x: Features of the training rows.
            y: Yields in t/ha.
        """
        self._model.fit(x.to_numpy(float), y)

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Predict yields.

        Args:
            x: Features, with the columns used in training.

        Returns:
            One yield in t/ha per row.
        """
        return np.asarray(self._model.predict(x.to_numpy(float)))

    def describe(self) -> str:
        """Describe the settings, also the ones that LightGBM has by default.

        Returns:
            Every parameter with its value.
        """
        return repr(sorted(self._model.get_params().items()))
