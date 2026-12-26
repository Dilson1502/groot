"""Check that a site is in Colombia and explain the usual mistakes."""

from src.io.schemas import dataset
from src.io.schemas import responses
from src.transforms import geography

SWAPPED = "swapped_coordinates"
POSITIVE_LONGITUDE = "positive_longitude"
OUTSIDE = "outside_colombia"
UNKNOWN_MUNICIPALITY = "unknown_municipality"
# Leave a margin around the outline, which is simplified, for sites on the coast
# or the border.
_OUTLINE_MARGIN_KM = 10
_MAX_LATITUDE = 90
_MAX_LONGITUDE = 180


def _is_in_country(point: dataset.Point, data: dataset.Dataset) -> bool:
    """Tell whether a point is in Colombia.

    Args:
        point: Point to check.
        data: Current dataset.

    Returns:
        Whether it is inside, or near enough to a municipality.
    """
    if abs(point.lat) > _MAX_LATITUDE or abs(point.lon) > _MAX_LONGITUDE:
        return False
    return geography.is_inside(point, data.metadata.outline) or any(
        geography.compute_distance_km(point, m.location) <= _OUTLINE_MARGIN_KM
        for m in data.municipalities
    )


def find_problem(
    site: dataset.Point, data: dataset.Dataset
) -> responses.InvalidSite | None:
    """Explain why a site is rejected.

    Args:
        site: Site to check.
        data: Current dataset.

    Returns:
        The problem, or None when the site is in Colombia.
    """
    if _is_in_country(site, data):
        return None
    for code, guess in (
        (SWAPPED, dataset.Point(site.lon, site.lat)),
        (POSITIVE_LONGITUDE, dataset.Point(site.lat, -site.lon)),
    ):
        if _is_in_country(guess, data):
            return responses.InvalidSite(code, guess)
    return responses.InvalidSite(OUTSIDE, None)
