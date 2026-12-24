"""Reads every raw source at once. Optional sources may be missing."""

import logging
import pathlib
from collections.abc import Callable
from typing import TypeVar

from src.config import settings
from src.io.readers import climate
from src.io.readers import eva
from src.io.readers import markets
from src.io.readers import municipalities as municipalities_reader
from src.io.readers import territory
from src.io.schemas import sources

_LOG = logging.getLogger(__name__)
_T = TypeVar("_T")


def _optional(name: str, read: Callable[[], _T]) -> _T | None:
    """Returns None when the files of an optional source were never downloaded."""
    try:
        return read()
    except FileNotFoundError as error:
        _LOG.warning("Going on without %s: %s", name, error)
        return None


def read(raw: pathlib.Path) -> sources.SourceData:
    """Reads the raw folder, with the climate up to the last complete yield year."""
    last_year = eva.last_complete_year(raw)
    municipalities = municipalities_reader.read(raw)
    return sources.SourceData(
        records=eva.read(raw),
        municipalities=municipalities,
        harvest_calendars=climate.read_harvest_calendar(raw),
        suitability={c: territory.read_suitability(raw, c) for c in settings.CROPS},
        power=climate.read_power(raw, last_year),
        oni=climate.read_oni(raw),
        federation_monthly_t=markets.read_monthly_production_t(raw),
        domestic_price=markets.read_domestic_price(raw),
        plantation_technology=markets.read_plantation_technology(raw),
        chirps=_optional(
            "CHIRPS", lambda: climate.read_chirps(raw, municipalities, last_year)),
        soils=_optional("soils", lambda: territory.read_soils(raw)),
        coca=_optional("coca", lambda: territory.read_coca(raw)),
        credit=_optional(
            "credit", lambda: {c: territory.read_credit(raw, c) for c in settings.CROPS}),
        world_prices=_optional("world prices", lambda: markets.read_world_prices(raw)),
    )
