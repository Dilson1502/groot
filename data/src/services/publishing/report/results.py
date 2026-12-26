"""Look up the delivered results that several report sections need."""

from collections.abc import Mapping
import dataclasses
import types

import pandas as pd

from src.config import settings
from src.modeling.evaluation import schemes
from src.services.experiments import base
from src.services.experiments import location
from src.services.experiments import model_specs
from src.services.experiments import other_data
from src.services.publishing.report import formatting
from src.transforms.location import relative_yield

CLIMATE_MODELS: Mapping[str, str] = types.MappingProxyType({
    "ridge": model_specs.RIDGE_HISTORY_CLIMATE,
    "LightGBM": model_specs.LGBM_HISTORY_CLIMATE,
})


@dataclasses.dataclass(frozen=True)
class Results:
    """Hold the result tables and the sources that failed to download.

    Attributes:
        tables: Delivered tables, by name.
        unavailable: Sources that could not be downloaded.
        stale: Files that could not be refreshed.
    """

    tables: Mapping[str, pd.DataFrame]
    unavailable: tuple[str, ...]
    stale: tuple[str, ...]

    def __getitem__(self, name: str) -> pd.DataFrame:
        """Give access to a table.

        Args:
            name: Name of the table.

        Returns:
            The table.
        """
        return self.tables[name]

    @property
    def first_year(self) -> int:
        """Find the first year with yields."""
        return int(self["national_series"]["year"].min())

    @property
    def last_year(self) -> int:
        """Find the last year with yields."""
        return int(self["national_series"]["year"].max())

    @property
    def old_period(self) -> str:
        """Name the years before the reporting system changed."""
        return f"{self.first_year}-{settings.LAST_YEAR_OLD_SERIES}"

    @property
    def new_period(self) -> str:
        """Name the years since the reporting system changed."""
        return f"{settings.LAST_YEAR_OLD_SERIES + 1}-{self.last_year}"

    def find_climate(self, crop: str, model: str) -> pd.Series:
        """Find what climate adds in future years, with every test year.

        Args:
            crop: Crop.
            model: Key of `CLIMATE_MODELS`.

        Returns:
            Row of the climate contribution table.
        """
        return formatting.select(
            self["climate_contribution"],
            crop=crop,
            scheme=schemes.FUTURE_YEARS,
            subset=base.ALL,
            with_block=CLIMATE_MODELS[model],
        ).iloc[0]

    def find_federation(self, model: str) -> pd.Series:
        """Find what the Federation's yearly production adds.

        Args:
            model: Model of the Federation contribution table.

        Returns:
            Row with every test year.
        """
        table = self["federation_contribution"]
        table = table[table["subset"].str.startswith(base.ALL)]
        return formatting.select(
            table, model=model, block=other_data.FEDERATION_FULL_YEAR
        ).iloc[0]

    def find_location_tests(self, crop: str) -> pd.DataFrame:
        """Find the tests that resemble choosing a site.

        Args:
            crop: Crop.

        Returns:
            Every model trained on the old period and evaluated on the new one.
        """
        return formatting.select(
            self["location_validation"],
            crop=crop,
            trained_on=relative_yield.OLD,
            evaluated_on=relative_yield.NEW,
            scheme=location.HELD_OUT_MUNICIPALITY,
        )

    def find_neighbors(self, crop: str) -> pd.Series:
        """Find the test of the neighboring municipalities.

        Args:
            crop: Crop.

        Returns:
            Row of the location validation table.
        """
        return formatting.select(
            self.find_location_tests(crop), model=location.NEAREST
        ).iloc[0]
