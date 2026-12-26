"""Define the data structures shared by the modeling steps."""

from collections.abc import Mapping
import dataclasses

import pandas as pd

from src.io.schemas import climate


@dataclasses.dataclass(frozen=True)
class ModelingTable:
    """Hold the rows of one crop and its columns grouped by feature block.

    Attributes:
        crop: Crop identifier.
        rows: code, year, yield and every feature.
        blocks: Columns of each feature block.
        yearly_climate: Climate and ENSO blocks for every municipality and year,
            indexed by code and year; it also covers years without a yield
            record.
    """

    crop: str
    rows: pd.DataFrame
    blocks: dict[str, tuple[str, ...]]
    yearly_climate: pd.DataFrame

    def join_columns(self, *names: str) -> tuple[str, ...]:
        """Join the columns of several blocks.

        Args:
            *names: Names of the blocks.

        Returns:
            The columns, in order and without repetition.
        """
        return tuple(dict.fromkeys(c for n in names for c in self.blocks[n]))

    def replace_rows(self, rows: pd.DataFrame) -> "ModelingTable":
        """Copy the table with other rows.

        Args:
            rows: Rows of the copy.

        Returns:
            The new table.
        """
        return dataclasses.replace(self, rows=rows.reset_index(drop=True))


@dataclasses.dataclass(frozen=True)
class ExperimentContext:
    """Hold the prepared data that every experiment receives.

    Attributes:
        valid: Cleaned yield records.
        municipalities: Fixed attributes of each municipality.
        tables: Modeling table of each crop.
        suitability: Percentage of area in each suitability class, by crop.
        eva_national_t: Yearly coffee total in the EVA, before cleaning.
        federation_monthly_t: Monthly production reported by the Coffee
            Federation.
        adjusted_years: Years with a uniform adjustment, by crop.
    """

    valid: pd.DataFrame
    municipalities: pd.DataFrame
    tables: Mapping[str, ModelingTable]
    suitability: Mapping[str, pd.DataFrame]
    eva_national_t: pd.Series
    federation_monthly_t: pd.Series
    adjusted_years: Mapping[str, tuple[int, ...]]

    @property
    def last_year(self) -> int:
        """Give the last year with yield data."""
        return int(self.valid["year"].max())


@dataclasses.dataclass(frozen=True)
class PreparedData:
    """Hold everything that the later stages need.

    Attributes:
        context: Data for the experiments.
        audit: Audit tables, by name.
        power: NASA POWER climate.
        chirps: CHIRPS rainfall, or None when it could not be downloaded.
    """

    context: ExperimentContext
    audit: dict[str, pd.DataFrame]
    power: climate.MonthlyCube
    chirps: climate.MonthlyCube | None


@dataclasses.dataclass(frozen=True)
class Contribution:
    """Measure the change in R² when a feature block is added.

    Attributes:
        r2_without: R² without the block.
        r2_with: R² with the block.
        ci_low: Lower end of the 95% interval of the change.
        ci_high: Upper end of the 95% interval of the change.
    """

    r2_without: float
    r2_with: float
    ci_low: float
    ci_high: float

    @property
    def delta(self) -> float:
        """Change in R²."""
        return self.r2_with - self.r2_without
