"""Data structures shared by the modeling steps."""

import dataclasses
from collections.abc import Mapping

import pandas as pd

from src.io.schemas import climate


@dataclasses.dataclass(frozen=True)
class ModelingTable:
    """Rows of one crop and column names grouped by feature block.

    Attributes:
        crop: Crop identifier.
        rows: code, year, yield and every feature.
        blocks: Columns of each feature block.
        yearly_climate: Climate and ENSO blocks for every municipality and year, indexed by
            code and year; it also covers years without a yield record.
    """

    crop: str
    rows: pd.DataFrame
    blocks: dict[str, tuple[str, ...]]
    yearly_climate: pd.DataFrame

    def columns(self, *names: str) -> tuple[str, ...]:
        """Columns of several blocks, in order and without repetition."""
        return tuple(dict.fromkeys(c for n in names for c in self.blocks[n]))

    def with_rows(self, rows: pd.DataFrame) -> "ModelingTable":
        return dataclasses.replace(self, rows=rows.reset_index(drop=True))


@dataclasses.dataclass(frozen=True)
class ExperimentContext:
    """Prepared data received by every experiment.

    Attributes:
        valid: Cleaned yield records.
        municipalities: Fixed attributes of each municipality.
        tables: Modeling table of each crop.
        suitability: Percentage of area in each suitability class, by crop.
        eva_national_t: Yearly coffee total in the EVA, before cleaning.
        federation_monthly_t: Monthly production reported by the Coffee Federation.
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
        """Last year with yield data."""
        return int(self.valid["year"].max())


@dataclasses.dataclass(frozen=True)
class PreparedData:
    """Experiment context, audit tables and climate cubes."""

    context: ExperimentContext
    audit: dict[str, pd.DataFrame]
    power: climate.MonthlyCube
    chirps: climate.MonthlyCube | None


@dataclasses.dataclass(frozen=True)
class Contribution:
    """Change in R² when a feature block is added, with its 95 % interval."""

    r2_without: float
    r2_with: float
    ci_low: float
    ci_high: float

    @property
    def delta(self) -> float:
        return self.r2_with - self.r2_without
