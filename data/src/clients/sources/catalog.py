"""List of sources. Adding a source means writing its class and listing it here."""

import pathlib
from collections.abc import Sequence

from src.clients import http
from src.clients.sources import base
from src.clients.sources import climate
from src.clients.sources import geography
from src.clients.sources import markets
from src.clients.sources import open_data


def all_sources(raw: pathlib.Path, client: http.HttpClient) -> Sequence[base.Source]:
    """Sources in order: open data goes first because it decides the years and points."""
    return (
        open_data.CoreOpenData(), open_data.ComplementaryOpenData(),
        markets.CoffeeFederation(client), climate.OniIndex(), geography.CountryOutline(),
        markets.WorldBankPrices(client), geography.Elevation(raw), climate.NasaPower(raw),
        climate.Chirps(raw),
    )
