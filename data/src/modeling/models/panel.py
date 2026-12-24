"""Panel models with fixed effects."""

import numpy as np
import pandas as pd

_CENTERING_ITERATIONS = 200
_TOLERANCE = 1e-10


class FixedEffectsPanel:
    """One fixed effect per municipality plus a linear climate term.

    A municipality without training data receives the mean of the effects.
    """

    _GROUP = "code"

    def __init__(self) -> None:
        """Creates the model."""
        self._slopes = np.empty(0)
        self._effects = pd.Series(dtype=float)

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> None:
        """Estimates the slopes within each municipality, and its effect.

        Args:
            x: Climate variables and the `code` column.
            y: Yields in t/ha.
        """
        climate = self._climate(x)
        groups = x[self._GROUP].to_numpy()
        target = pd.Series(y, index=x.index)
        climate_means = climate.groupby(groups).transform("mean")
        target_means = target.groupby(groups).transform("mean")
        self._slopes = np.linalg.lstsq(
            (climate - climate_means).to_numpy(),
            (target - target_means).to_numpy(),
            rcond=None,
        )[0]
        rest = target - climate.to_numpy() @ self._slopes
        self._effects = rest.groupby(groups).mean()

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        """Adds the effect of the municipality to the climate term.

        Args:
            x: Climate variables and the `code` column.

        Returns:
            One yield in t/ha per row.
        """
        effects = x[self._GROUP].map(self._effects).fillna(self._effects.mean())
        return effects.to_numpy() + self._climate(x).to_numpy() @ self._slopes

    def _climate(self, x: pd.DataFrame) -> pd.DataFrame:
        """Separates the climate variables.

        Args:
            x: Climate variables and the `code` column.

        Returns:
            The table without the code.
        """
        return x.drop(columns=self._GROUP).astype(float)


def center(values: np.ndarray, groups: list[np.ndarray]) -> np.ndarray:
    """Removes the mean of each group.

    With several groups, alternates between them until it converges.

    Args:
        values: Matrix with one row per record.
        groups: Group of each record, once per fixed effect.

    Returns:
        The centered matrix.
    """
    centered = values - values.mean(axis=0)
    codes = [pd.factorize(g)[0] for g in groups]
    for _ in range(_CENTERING_ITERATIONS):
        previous = centered
        for code in codes:
            count = np.bincount(code)
            means = np.stack(
                [
                    np.bincount(code, centered[:, j]) / count
                    for j in range(centered.shape[1])
                ],
                axis=1,
            )
            centered = centered - means[code]
        if len(codes) == 1 or np.abs(centered - previous).max() < _TOLERANCE:
            break
    return centered


def within_r2(y: np.ndarray, x: np.ndarray, groups: list[np.ndarray]) -> float:
    """Measures the variation explained once fixed effects are removed.

    Args:
        y: Yields.
        x: Explanatory variables.
        groups: Group of each record, once per fixed effect.

    Returns:
        Share of the variation, between 0 and 1.
    """
    centered = center(np.column_stack([y, x]), groups)
    target, climate = centered[:, 0], centered[:, 1:]
    slopes = np.linalg.lstsq(climate, target, rcond=None)[0]
    return 1 - np.sum((target - climate @ slopes) ** 2) / np.sum(target**2)
