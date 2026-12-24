"""Published results, with the lookups that several report sections need."""

import dataclasses

import pandas as pd

from src.config import settings
from src.modeling.evaluation import schemes
from src.services.experiments import base
from src.services.experiments import location
from src.services.experiments import model_specs
from src.services.experiments import other_data
from src.services.publishing.report import formatting
from src.transforms.location import relative_yield

CLIMATE_MODELS = {
    "ridge": model_specs.RIDGE_HISTORY_CLIMATE, "LightGBM": model_specs.LGBM_HISTORY_CLIMATE}


@dataclasses.dataclass(frozen=True)
class Results:
    """Result tables and sources that failed in the last download.

    Attributes:
        tables: Published tables, by internal name.
        unavailable: Sources that could not be downloaded.
        stale: Files that could not be refreshed.
    """

    tables: dict[str, pd.DataFrame]
    unavailable: tuple[str, ...]
    stale: tuple[str, ...]

    def __getitem__(self, name: str) -> pd.DataFrame:
        return self.tables[name]

    @property
    def first_year(self) -> int:
        return int(self["national_series"]["year"].min())

    @property
    def last_year(self) -> int:
        return int(self["national_series"]["year"].max())

    @property
    def old_period(self) -> str:
        return f"{self.first_year}-{settings.LAST_YEAR_OLD_SERIES}"

    @property
    def new_period(self) -> str:
        return f"{settings.LAST_YEAR_OLD_SERIES + 1}-{self.last_year}"

    def climate(self, crop: str, model: str) -> pd.Series:
        """What climate adds in future years, with every test year."""
        return formatting.select(
            self["climate_contribution"], crop=crop, scheme=schemes.FUTURE_YEARS,
            subset=base.ALL, with_block=CLIMATE_MODELS[model]).iloc[0]

    def federation(self, model: str) -> pd.Series:
        """What the Federation's yearly production adds, with every test year."""
        table = self["federation_contribution"]
        table = table[table["subset"].str.startswith(base.ALL)]
        return formatting.select(
            table, model=model, block=other_data.FEDERATION_FULL_YEAR).iloc[0]

    def location_tests(self, crop: str) -> pd.DataFrame:
        """Every model trained on the old period and evaluated on the new one."""
        return formatting.select(
            self["location_validation"], crop=crop, trained_on=relative_yield.OLD,
            evaluated_on=relative_yield.NEW, scheme=location.HELD_OUT_MUNICIPALITY)

    def neighbors(self, crop: str) -> pd.Series:
        return formatting.select(self.location_tests(crop), model=location.NEAREST).iloc[0]
