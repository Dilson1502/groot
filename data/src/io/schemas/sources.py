"""Everything the preparation step reads from the raw folder."""

import dataclasses
from collections.abc import Mapping

import pandas as pd

from src.io.schemas import climate


@dataclasses.dataclass(frozen=True)
class SourceData:
    """Raw data already parsed. Fields that may be None come from optional sources.

    Attributes:
        records: Yield records of both EVA series, before cleaning.
        municipalities: Fixed attributes of each municipality.
        harvest_calendars: Monthly share of the harvest, by crop.
        suitability: Percentage of area in each suitability class, by crop.
        power: NASA POWER climate.
        oni: Monthly El Niño / La Niña index.
        federation_monthly_t: Monthly coffee production of the Federation.
        domestic_price: Domestic coffee price.
        plantation_technology: Coffee area by technology class.
        chirps: CHIRPS rainfall.
        soils: Soil analyses.
        coca: Hectares of coca.
        credit: Farm credit, by crop.
        world_prices: International prices, one column per crop.
    """

    records: pd.DataFrame
    municipalities: pd.DataFrame
    harvest_calendars: Mapping[str, pd.DataFrame]
    suitability: Mapping[str, pd.DataFrame]
    power: climate.MonthlyCube
    oni: pd.Series
    federation_monthly_t: pd.Series
    domestic_price: pd.Series
    plantation_technology: pd.DataFrame
    chirps: climate.MonthlyCube | None
    soils: pd.DataFrame | None
    coca: pd.Series | None
    credit: Mapping[str, pd.Series] | None
    world_prices: pd.DataFrame | None
