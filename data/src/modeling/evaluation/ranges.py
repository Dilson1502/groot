"""Correct predicted quantiles with the errors of earlier years.

Every function takes the predicted quantiles to correct, and the actual yields
and predicted quantiles of earlier years. The columns are those of
`quantiles.QUANTILES`.
"""

from collections.abc import Callable

import numpy as np

from src.config import units
from src.modeling.models import quantiles

NOMINAL_PCT = 80
INNER_NOMINAL_PCT = 50
MIN_ERROR_YEARS = 3
_CENTER = len(quantiles.QUANTILES) // 2

Correction = Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray]


def keep_unchanged(
    predicted: np.ndarray, past_actual: np.ndarray, past_predicted: np.ndarray
) -> np.ndarray:
    """Keep the quantiles that the model gave.

    Args:
        predicted: Quantiles to correct.
        past_actual: Yields of earlier years, which are not used.
        past_predicted: Their predicted quantiles, which are not used.

    Returns:
        The same quantiles.
    """
    del past_actual, past_predicted
    return predicted


def add_errors(
    predicted: np.ndarray, past_actual: np.ndarray, past_predicted: np.ndarray
) -> np.ndarray:
    """Add to each column the quantile of its earlier errors.

    Args:
        predicted: Quantiles to correct.
        past_actual: Yields of earlier years.
        past_predicted: Their predicted quantiles.

    Returns:
        The corrected quantiles.
    """
    errors = past_actual[:, None] - past_predicted
    shift = [
        np.quantile(errors[:, i], q) for i, q in enumerate(quantiles.QUANTILES)
    ]
    return predicted + np.array(shift)


def correct_conformally(
    predicted: np.ndarray, past_actual: np.ndarray, past_predicted: np.ndarray
) -> np.ndarray:
    """Move each pair of limits so that it would have contained its share.

    It is conformalized quantile regression: the distance from each earlier
    yield to its limits, negative when it was inside, tells how much the range
    has to grow or shrink.

    Args:
        predicted: Quantiles to correct.
        past_actual: Yields of earlier years.
        past_predicted: Their predicted quantiles.

    Returns:
        The corrected quantiles. The central one does not change.
    """
    output = predicted.copy()
    center = predicted[:, _CENTER]
    for low in range(_CENTER):
        high = len(quantiles.QUANTILES) - 1 - low
        share = quantiles.QUANTILES[high] - quantiles.QUANTILES[low]
        distance = np.maximum(
            past_predicted[:, low] - past_actual,
            past_actual - past_predicted[:, high],
        )
        margin = np.quantile(distance, share)
        output[:, low] = np.minimum(predicted[:, low] - margin, center)
        output[:, high] = np.maximum(predicted[:, high] + margin, center)
    return np.sort(output, axis=1)


def correct_by_year(
    actual: np.ndarray,
    predicted: np.ndarray,
    years: np.ndarray,
    correct: Correction,
    years_ahead: int = 1,
) -> np.ndarray:
    """Correct each year only with what was known when it was forecast.

    Args:
        actual: Observed yields.
        predicted: Out-of-sample quantiles of the same rows.
        years: Year of each row.
        correct: Correction to apply.
        years_ahead: Years between the last known one and the forecast one.

    Returns:
        The quantiles, never negative. They are missing in the first years,
        which do not have enough earlier errors.
    """
    output = np.full(predicted.shape, np.nan)
    for year in np.unique(years):
        now, before = years == year, years <= year - years_ahead
        if len(np.unique(years[before])) < MIN_ERROR_YEARS:
            continue
        output[now] = correct(predicted[now], actual[before], predicted[before])
    return np.maximum(output, 0)


def count_hits(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """Count the yields inside and outside their range.

    Args:
        actual: Observed yields.
        predicted: Quantiles of the same rows.

    Returns:
        Number of rows, percentages and mean width.
    """
    low, inner_low, _, inner_high, high = predicted.T
    below = units.PERCENT * (actual < low).mean()
    above = units.PERCENT * (actual > high).mean()
    inside = (actual >= inner_low) & (actual <= inner_high)
    return {
        "n": len(actual),
        "coverage_pct": units.PERCENT - below - above,
        "below_pct": below,
        "above_pct": above,
        "inner_coverage_pct": units.PERCENT * inside.mean(),
        "mean_width": (high - low).mean(),
    }


def compute_pinball_loss(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Measure the error of the quantiles: wide and wrong ranges both cost.

    Args:
        actual: Observed yields.
        predicted: Quantiles of the same rows.

    Returns:
        Mean loss over rows and quantiles, in t/ha.
    """
    error = actual[:, None] - predicted
    q = np.array(quantiles.QUANTILES)
    return float(np.mean(np.maximum(q * error, (q - 1) * error)))
