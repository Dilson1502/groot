"""Yield zones: summary of the nearest municipalities."""

from collections.abc import Sequence
import math

from src.io.schemas import dataset
from src.io.schemas import responses

# The expected range goes from the 10th to the 90th percentile of the neighbors.
_RANGE = (0.1, 0.9)


def quantile(values: Sequence[float], q: float) -> float:
    """Computes a quantile with linear interpolation.

    Args:
        values: Values, in any order.
        q: Quantile between 0 and 1.

    Returns:
        The quantile.
    """
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def classify(
    relative_yield: float, cuts: Sequence[float]
) -> responses.YieldClass:
    """Finds the class of a zone.

    Args:
        relative_yield: Mean of the neighbors against the national yield.
        cuts: The two tercile cuts.

    Returns:
        The class.
    """
    if relative_yield <= cuts[0]:
        return responses.YieldClass.LOW
    if relative_yield <= cuts[1]:
        return responses.YieldClass.MEDIUM
    return responses.YieldClass.HIGH


def summarize_period(
    by_distance: Sequence[dataset.Municipality],
    crop: dataset.Crop,
    period: dataset.Period,
    metadata: dataset.Metadata,
) -> responses.PeriodZone | None:
    """Summarizes the nearest municipalities with data in a period.

    Args:
        by_distance: Municipalities with the crop, from nearest to farthest.
        crop: Crop to summarize.
        period: Group of years.
        metadata: Validation results and parameters.

    Returns:
        The zone, or None when there are not enough municipalities with data.
    """
    validation = metadata.crops[crop]
    values = [
        m.crops[crop].relative_yield[period]
        for m in by_distance
        if period in m.crops[crop].relative_yield
    ][: metadata.neighbors]
    if len(values) < metadata.neighbors:
        return None
    relative = sum(values) / len(values)
    national = validation.national_yield[period]
    low, high = (quantile(values, q) * national for q in _RANGE)
    return responses.PeriodZone(
        yield_class=classify(relative, validation.tercile_cuts[period]),
        relative_yield=relative,
        mean_t_ha=relative * national,
        low_t_ha=low,
        high_t_ha=high,
        national_t_ha=national,
    )
