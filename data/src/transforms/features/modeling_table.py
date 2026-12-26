"""Build the modeling table: one row per crop, municipality and year."""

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
CHIRPS, SUITABILITY, SOILS, CREDIT, PRICES, TECHNOLOGY = (
    "chirps",
    "suitability",
    "soils",
    "credit",
    "prices",
    "technology",
)
LOCATION_COLUMNS = ("lat", "lon", "elevation")


class ModelingTableBuilder:
    """Join history, climate and context in a single table per crop."""

    def __init__(self, data: sources.SourceData) -> None:
        """Create the builder.

        Args:
            data: Raw data already parsed.
        """
        self._data = data

    def build(self, valid: pd.DataFrame, crop: str) -> modeling.ModelingTable:
        """Build the table of one crop.

        Args:
            valid: Cleaned yield records of every crop.
            crop: Crop identifier.

        Returns:
            Table with the records that have data for the previous year, so that
            every model is compared on the same rows.
        """
        records = valid[valid["crop"] == crop].reset_index(drop=True)
        power, first_year = self._data.power, int(records["year"].min())
        climate = self._aggregate_by_phase(power, crop, first_year)
        enso = self._aggregate_by_phase(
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
            LOCATION: context_blocks.repeat_fixed(location, records),
            CLIMATE: context_blocks.align_with_records(climate, records),
            ENSO: context_blocks.align_with_records(enso, records),
            CLIMATOLOGY: context_blocks.repeat_fixed(
                self._average_climate(), records
            ),
            **self._build_context(crop, records, first_year),
        }
        blocks = {name: tuple(part.columns) for name, part in parts.items()}
        # Include coordinates and elevation in the history, by definition.
        blocks[HISTORY] += LOCATION_COLUMNS
        rows = pd.concat(
            [records[["crop", "code", "year", "yield_t_ha"]], *parts.values()],
            axis=1,
        )
        rows = rows[rows["lag1"].notna()].reset_index(drop=True)
        return modeling.ModelingTable(crop, rows, blocks, climate.join(enso))

    def _aggregate_by_phase(
        self, cube: climate_schemas.MonthlyCube, crop: str, first_year: int
    ) -> pd.DataFrame:
        """Aggregate a cube by crop phase.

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

    def _average_climate(self) -> pd.DataFrame:
        """Average the climate of the baseline period.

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

    def _build_context(
        self, crop: str, records: pd.DataFrame, first_year: int
    ) -> dict[str, pd.DataFrame]:
        """Build the complementary blocks.

        Args:
            crop: Crop.
            records: Records of the crop.
            first_year: First harvest year.

        Returns:
            Blocks by name, without the ones that could not be downloaded.
        """
        data = self._data
        parts = {
            SUITABILITY: context_blocks.repeat_fixed(
                data.suitability[crop], records
            )
        }
        if data.soils is not None:
            parts[SOILS] = context_blocks.repeat_fixed(
                context_blocks.compute_soil_medians(
                    data.soils, data.municipalities
                ),
                records,
            )
        if data.credit is not None:
            area = records.set_index(["code", "year"])["harvested_ha"]
            previous_area = area.reindex(
                pd.MultiIndex.from_arrays([
                    records["code"],
                    records["year"] - 1,
                ])
            )
            parts[CREDIT] = context_blocks.build_credit(
                data.credit[crop], records, previous_area
            )
        if data.world_prices is not None:
            monthly = {"world": data.world_prices[crop]}
            if crop == settings.COFFEE:
                monthly["domestic"] = data.domestic_price
            parts[PRICES] = context_blocks.compare_prices(monthly, records)
        if data.chirps is not None:
            parts[CHIRPS] = context_blocks.align_with_records(
                self._aggregate_by_phase(data.chirps, crop, first_year), records
            )
        if crop == settings.COFFEE:
            parts[TECHNOLOGY] = context_blocks.build_plantation_technology(
                data.plantation_technology, data.municipalities, records
            )
        return parts
