"""Builds the modeling table: one row per crop, municipality and year."""

import pandas as pd

from src.config import settings
from src.io.schemas import climate as climate_schemas
from src.io.schemas import modeling
from src.io.schemas import sources
from src.transforms.climate import anomalies
from src.transforms.climate import crop_phases
from src.transforms.features import context_blocks
from src.transforms.features import history

HISTORY, LOCATION, CLIMATE, ENSO, CLIMATOLOGY = (
    "history",
    "location",
    "climate",
    "enso",
    "climatology",
)
CHIRPS, SUITABILITY, SOILS, COCA, CREDIT, PRICES, TECHNOLOGY = (
    "chirps",
    "suitability",
    "soils",
    "coca",
    "credit",
    "prices",
    "technology",
)
LOCATION_COLUMNS = ("lat", "lon", "elevation")


class ModelingTableBuilder:
    """Joins history, climate and context in a single table per crop."""

    def __init__(self, data: sources.SourceData) -> None:
        """Creates the builder.

        Args:
            data: Raw data already parsed.
        """
        self._data = data

    def build(self, valid: pd.DataFrame, crop: str) -> modeling.ModelingTable:
        """Builds the table of one crop.

        Args:
            valid: Cleaned yield records of every crop.
            crop: Crop identifier.

        Returns:
            Table with the records that have data for the previous year, so that
            every model is compared on the same rows.
        """
        records = valid[valid["crop"] == crop].reset_index(drop=True)
        power, first_year = self._data.power, int(records["year"].min())
        climate = self._by_phase(power, crop, first_year)
        enso = self._by_phase(
            anomalies.build_oni_cube(
                self._data.oni, power.codes, power.last_year
            ),
            crop,
            first_year,
        )
        location = self._data.municipalities.set_index("code")[
            list(LOCATION_COLUMNS)
        ]
        parts = {
            HISTORY: history.build_history(records),
            LOCATION: context_blocks.fixed(location, records),
            CLIMATE: context_blocks.align(climate, records),
            ENSO: context_blocks.align(enso, records),
            CLIMATOLOGY: context_blocks.fixed(self._climatology(), records),
            **self._context(crop, records, first_year),
        }
        blocks = {name: tuple(part.columns) for name, part in parts.items()}
        # The history block includes coordinates and elevation by definition.
        blocks[HISTORY] += LOCATION_COLUMNS
        rows = pd.concat(
            [records[["crop", "code", "year", "yield_t_ha"]], *parts.values()],
            axis=1,
        )
        rows = rows[rows["lag1"].notna()].reset_index(drop=True)
        return modeling.ModelingTable(crop, rows, blocks, climate.join(enso))

    def _by_phase(
        self, cube: climate_schemas.MonthlyCube, crop: str, first_year: int
    ) -> pd.DataFrame:
        """Aggregates a cube by crop phase.

        Args:
            cube: Monthly climate.
            crop: Crop.
            first_year: First harvest year.

        Returns:
            Table indexed by code and year.
        """
        return crop_phases.aggregate_by_phase(
            cube,
            crop,
            self._data.harvest_calendars[crop],
            range(first_year, cube.last_year + 1),
        )

    def _climatology(self) -> pd.DataFrame:
        """Averages the climate of the baseline period.

        Returns:
            Table indexed by code, with one column per variable.
        """
        power = self._data.power
        mean, _ = anomalies.compute_climatology(power)
        return pd.DataFrame(
            mean.mean(axis=2),
            index=pd.Index(power.codes, name="code"),
            columns=[f"level_{v}" for v in power.variables],
        )

    def _context(
        self, crop: str, records: pd.DataFrame, first_year: int
    ) -> dict[str, pd.DataFrame]:
        """Builds the complementary blocks.

        Args:
            crop: Crop.
            records: Records of the crop.
            first_year: First harvest year.

        Returns:
            Blocks by name, without the ones that could not be downloaded.
        """
        data = self._data
        parts = {
            SUITABILITY: context_blocks.fixed(data.suitability[crop], records)
        }
        if data.soils is not None:
            parts[SOILS] = context_blocks.fixed(
                context_blocks.soil_medians(data.soils, data.municipalities),
                records,
            )
        if data.coca is not None:
            parts[COCA] = context_blocks.coca(data.coca, records)
        if data.credit is not None:
            area = records.set_index(["code", "year"])["harvested_ha"]
            previous_area = area.reindex(
                pd.MultiIndex.from_arrays([
                    records["code"],
                    records["year"] - 1,
                ])
            )
            parts[CREDIT] = context_blocks.credit(
                data.credit[crop], records, previous_area
            )
        if data.world_prices is not None:
            monthly = {"world": data.world_prices[crop]}
            if crop == settings.COFFEE:
                monthly["domestic"] = data.domestic_price
            parts[PRICES] = context_blocks.prices(monthly, records)
        if data.chirps is not None:
            parts[CHIRPS] = context_blocks.align(
                self._by_phase(data.chirps, crop, first_year), records
            )
        if crop == settings.COFFEE:
            parts[TECHNOLOGY] = context_blocks.plantation_technology(
                data.plantation_technology, data.municipalities, records
            )
        return parts
