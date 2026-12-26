"""Assess a site from what was reported around it."""

from collections.abc import Sequence

from src.io.schemas import dataset
from src.io.schemas import responses
from src.services import site_validation
from src.transforms import geography
from src.transforms import warming
from src.transforms import zones

_Ranked = Sequence[tuple[float, dataset.Municipality]]

_DISTANCE_DECIMALS = 2


def _choose_municipality(
    ranked: _Ranked, code: str | None
) -> tuple[float, dataset.Municipality] | None:
    """Find the municipality that the assessment describes.

    Args:
        ranked: Distances and municipalities, from nearest to farthest.
        code: Code of the chosen one, or None to take the nearest.

    Returns:
        Its distance and the municipality, or None when the code is unknown.
    """
    if code is None:
        return ranked[0]
    return next((item for item in ranked if item[1].code == code), None)


def _describe_municipality(
    item: tuple[float, dataset.Municipality],
) -> responses.NearbyMunicipality:
    """Describe a municipality and its distance.

    Args:
        item: Distance in km and municipality.

    Returns:
        The entry of the response.
    """
    km, m = item
    return responses.NearbyMunicipality(
        m.code, m.name, m.department, round(km, _DISTANCE_DECIMALS)
    )


def _decide_status(
    nearest_km: float, crop: dataset.Crop, metadata: dataset.Metadata
) -> responses.Status:
    """Decide whether the zone can be classified.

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


def _find_elevation_range(
    neighbors: _Ranked,
) -> responses.NeighborElevation | None:
    """Find the range of elevations of the neighbors.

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
    site: dataset.Point,
    crop: dataset.Crop,
    data: dataset.Dataset,
    municipality_code: str | None = None,
) -> responses.SiteAssessment | responses.InvalidSite:
    """Summarize what happened around a site.

    The zone is that of the site. The history, the forecast and the climate are
    those of the chosen municipality, even if another seat is nearer.

    Args:
        site: Site to assess.
        crop: Crop.
        data: Current dataset.
        municipality_code: Municipality of the site. Without it, the one with
            the nearest seat is used.

    Returns:
        The assessment, or why the site is rejected.
    """
    problem = site_validation.find_problem(site, data)
    if problem:
        return problem
    metadata = data.metadata
    ranked = geography.sort_by_distance(site, data.municipalities)
    chosen = _choose_municipality(ranked, municipality_code)
    if chosen is None:
        return responses.InvalidSite(site_validation.UNKNOWN_MUNICIPALITY, None)
    with_crop = [item for item in ranked if item[1].has_yields_of(crop)]
    municipality = chosen[1]
    status = _decide_status(with_crop[0][0], crop, metadata)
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
        municipality=_describe_municipality(chosen),
        nearest_with_crop=_describe_municipality(with_crop[0]),
        zone=zone,
        neighbor_elevation=(
            None
            if status is responses.Status.TOO_FAR
            else _find_elevation_range(with_crop[: metadata.neighbors])
        ),
        monthly_rainfall_mm=municipality.monthly_rainfall_mm,
        warming=None
        if trend is None
        else warming.convert_to_elevation(trend, metadata),
        crop_record=municipality.crops.get(crop),
        forecast=municipality.forecasts.get(crop, ()),
    )
