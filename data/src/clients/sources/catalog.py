"""List of sources. A new source needs its class and an entry here."""

from collections.abc import Sequence
import pathlib

from src.clients import http
from src.clients.sources import base
from src.clients.sources import climate
from src.clients.sources import geography
from src.clients.sources import markets
from src.clients.sources import open_data


def all_sources(
    raw: pathlib.Path, client: http.HttpClient
) -> Sequence[base.Source]:
    """Lists the sources in order.

    Open data goes first because it decides the years and the points of the
    others.

    Args:
        raw: Raw data folder.
        client: HTTP client.

    Returns:
        One object per source.
    """
    return (
        open_data.CoreOpenData(),
        open_data.ComplementaryOpenData(),
        markets.CoffeeFederation(client),
        climate.OniIndex(),
        geography.CountryOutline(),
        markets.WorldBankPrices(client),
        geography.Elevation(raw),
        climate.NasaPower(raw),
        climate.Chirps(raw),
    )
