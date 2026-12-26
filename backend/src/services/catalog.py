"""Prepare the lists used to fill in the application."""

from src.io.schemas import dataset
from src.io.schemas import responses
from src.transforms import geography
from src.transforms import zones


def _classify_zones(
    data: dataset.Dataset, crop: dataset.Crop
) -> dict[str, responses.YieldClass]:
    """Classify the zone around the seat of each municipality with a crop.

    Args:
        data: Current dataset.
        crop: Crop.

    Returns:
        Class by code of the municipality. It is empty when the zones of the
        crop cannot be classified.
    """
    validation = data.metadata.crops.get(crop)
    if validation is None or not validation.zone_supported:
        return {}
    growers = [m for m in data.municipalities if m.has_yields_of(crop)]
    classes = {}
    for municipality in growers:
        ranked = geography.sort_by_distance(municipality.location, growers)
        zone = zones.summarize_period(
            [m for _, m in ranked], crop, dataset.Period.ALL, data.metadata
        )
        if zone:
            classes[municipality.code] = zone.yield_class
    return classes


class Catalog:
    """List the municipalities.

    Classifying every zone compares each municipality with all the others, so
    the list is kept until the dataset changes.
    """

    def __init__(self) -> None:
        """Create the catalog, without any list yet."""
        self._latest: (
            tuple[dataset.Dataset, list[responses.MunicipalitySummary]] | None
        ) = None

    def list_municipalities(
        self, data: dataset.Dataset
    ) -> list[responses.MunicipalitySummary]:
        """List every municipality with its crops and the class of its zone.

        Args:
            data: Current dataset.

        Returns:
            One entry per municipality.
        """
        latest = self._latest
        if latest and latest[0] is data:
            return latest[1]
        classes = {crop: _classify_zones(data, crop) for crop in dataset.Crop}
        summaries = [
            responses.MunicipalitySummary(
                m.code,
                m.name,
                m.department,
                m.location.lat,
                m.location.lon,
                m.elevation_m,
                tuple(c for c in dataset.Crop if m.has_yields_of(c)),
                {c: of[m.code] for c, of in classes.items() if m.code in of},
            )
            for m in data.municipalities
        ]
        self._latest = (data, summaries)
        return summaries
