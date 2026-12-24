"""Lists used to fill in the application."""

from src.io.schemas import dataset
from src.io.schemas import responses


def list_municipalities(data: dataset.Dataset) -> list[responses.MunicipalitySummary]:
    """Every municipality with the crops that have yield records there."""
    return [
        responses.MunicipalitySummary(
            m.code, m.name, m.department, m.location.lat, m.location.lon,
            tuple(c for c in dataset.Crop if m.grows(c)))
        for m in data.municipalities]
