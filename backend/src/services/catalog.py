"""Lists used to fill in the application."""

from src.io.schemas import dataset
from src.io.schemas import responses


def list_municipalities(
    data: dataset.Dataset,
) -> list[responses.MunicipalitySummary]:
    """Lists every municipality with the crops that have yields there.

    Args:
        data: Current dataset.

    Returns:
        One entry per municipality.
    """
    return [
        responses.MunicipalitySummary(
            m.code,
            m.name,
            m.department,
            m.location.lat,
            m.location.lon,
            m.elevation_m,
            tuple(c for c in dataset.Crop if m.grows(c)),
        )
        for m in data.municipalities
    ]
