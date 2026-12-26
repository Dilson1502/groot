"""Assesses a site from what was reported around it."""

from collections.abc import Sequence

from src.io.schemas import dataset
from src.io.schemas import responses
from src.services import site_validation
from src.transforms import geography
from src.transforms import warming
from src.transforms import zones

_Ranked = Sequence[tuple[float, dataset.Municipality]]


def _describe(
    item: tuple[float, dataset.Municipality],
) -> responses.NearbyMunicipality:
    """Describes a municipality and its distance.

    Args:
        item: Distance in km and municipality.

    Returns:
        The entry of the response.
    """
    km, m = item
    return responses.NearbyMunicipality(
        m.code, m.name, m.department, round(km, 2)
    )


def _status(
    nearest_km: float, crop: dataset.Crop, metadata: dataset.Metadata
) -> responses.Status:
    """Decides whether the zone can be classified.

    Args:
        nearest_km: Distance to the nearest municipality with the crop.
        crop: Crop.
        metadata: Validation results and parameters.

    Returns:
        The outcome.
    """
    if nearest_km > metadata.max_distance_km:
        return responses.Status.TOO_FAR
    if not metadata.crops[crop].zone_supported:
        return responses.Status.NOT_SUPPORTED
    return responses.Status.CLASSIFIED


def _neighbor_elevation(
    neighbors: _Ranked,
) -> responses.NeighborElevation | None:
    """Finds the range of elevations of the neighbors.

    Args:
        neighbors: Distances and municipalities.

    Returns:
        The range, or None when no elevation is known.
    """
    heights = [m.elevation_m for _, m in neighbors if m.elevation_m is not None]
    return (
        responses.NeighborElevation(min(heights), max(heights))
        if heights
        else None
    )


def assess(
    site: dataset.Point, crop: dataset.Crop, data: dataset.Dataset
) -> responses.SiteAssessment | responses.InvalidSite:
    """Summarizes what happened around a site.

    Args:
        site: Site to assess.
        crop: Crop.
        data: Current dataset.

    Returns:
        The assessment, or why the site is rejected.
    """
    problem = site_validation.find_problem(site, data)
    if problem:
        return problem
    metadata = data.metadata
    ranked = sorted(
        (
            (geography.distance_km(site, m.location), m)
            for m in data.municipalities
        ),
        key=lambda item: (item[0], item[1].code),
    )
    with_crop = [item for item in ranked if item[1].grows(crop)]
    municipality = ranked[0][1]
    status = _status(with_crop[0][0], crop, metadata)
    zone: dict[str, responses.PeriodZone | None] | None = None
    if status is responses.Status.CLASSIFIED:
        candidates = [m for _, m in with_crop]
        zone = {
            p: zones.summarize_period(candidates, crop, p, metadata)
            for p in dataset.Period
        }
    trend = municipality.warming_c_per_decade
    return responses.SiteAssessment(
        crop=crop,
        site=site,
        status=status,
        municipality=_describe(ranked[0]),
        nearest_with_crop=_describe(with_crop[0]),
        zone=zone,
        neighbor_elevation=(
            None
            if status is responses.Status.TOO_FAR
            else _neighbor_elevation(with_crop[: metadata.neighbors])
        ),
        monthly_rainfall_mm=municipality.monthly_rainfall_mm,
        warming=None
        if trend is None
        else warming.equivalent_elevation(trend, metadata),
        crop_record=municipality.crops.get(crop),
        forecast=municipality.forecasts.get(crop, ()),
    )
