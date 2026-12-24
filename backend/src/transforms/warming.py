"""Observed warming expressed as a change of elevation."""

import math

from src.io.schemas import dataset
from src.io.schemas import responses


def equivalent_elevation(
    degrees_per_decade: float, metadata: dataset.Metadata
) -> responses.Warming:
    """Turns a trend into degrees and the change of elevation that equals it.

    Args:
        degrees_per_decade: Temperature trend.
        metadata: Parameters.

    Returns:
        Degrees and meters, the latter rounded to tens.
    """
    degrees = degrees_per_decade * metadata.trend_years / 10
    tens = math.floor(degrees / metadata.lapse_rate_c_per_km * 100 + 0.5)
    return responses.Warming(degrees, tens * 10, metadata.trend_years)
