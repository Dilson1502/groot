"""Express the observed warming as a change of elevation."""

import math

from src.io.schemas import dataset
from src.io.schemas import responses

_YEARS_PER_DECADE = 10
_METERS_PER_KM = 1000
# Round the change of elevation to tens: the trend is not more precise.
_ROUNDING_M = 10


def convert_to_elevation(
    degrees_per_decade: float, metadata: dataset.Metadata
) -> responses.Warming:
    """Turn a trend into degrees and the change of elevation that equals it.

    Args:
        degrees_per_decade: Temperature trend.
        metadata: Parameters.

    Returns:
        Degrees and meters, the latter rounded to tens.
    """
    degrees = degrees_per_decade * metadata.trend_years / _YEARS_PER_DECADE
    steps_per_km = _METERS_PER_KM // _ROUNDING_M
    # Add a half before the floor, to round halves up.
    steps = math.floor(
        degrees / metadata.lapse_rate_c_per_km * steps_per_km + 0.5
    )
    return responses.Warming(degrees, steps * _ROUNDING_M, metadata.trend_years)
