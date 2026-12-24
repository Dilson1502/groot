"""Distances and position of a point within the country."""

from collections.abc import Iterable
from collections.abc import Sequence
import math

from src.io.schemas import dataset

_EARTH_RADIUS_KM = 6371.0


def distance_km(a: dataset.Point, b: dataset.Point) -> float:
    """Computes the great-circle distance between two points.

    Args:
        a: First point.
        b: Second point.

    Returns:
        Kilometers.
    """
    lat_a, lon_a, lat_b, lon_b = map(math.radians, (a.lat, a.lon, b.lat, b.lon))
    h = (
        math.sin((lat_b - lat_a) / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def is_inside(
    point: dataset.Point, rings: Iterable[Sequence[Sequence[float]]]
) -> bool:
    """Tells whether a point is inside a polygon (even-odd rule).

    Args:
        point: Point to check.
        rings: Rings of [lon, lat] points.

    Returns:
        Whether it is inside.
    """
    inside = False
    for ring in rings:
        for (xi, yi), (xj, yj) in zip(
            ring, (ring[-1], *ring[:-1]), strict=True
        ):
            if (yi > point.lat) != (yj > point.lat) and (
                point.lon < (xj - xi) * (point.lat - yi) / (yj - yi) + xi
            ):
                inside = not inside
    return inside
