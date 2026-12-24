"""Input data: what the pipeline publishes for the backend."""

import dataclasses
import enum
from collections.abc import Mapping


class DatasetUnavailableError(Exception):
    """The database does not answer or the pipeline has not published yet."""


class Crop(enum.StrEnum):
    """Crops covered by the project."""

    COFFEE = "coffee"
    COCOA = "cocoa"


class Period(enum.StrEnum):
    """Groups of years: before and after the reporting system changed, and all of them."""

    OLD = "old"
    NEW = "new"
    ALL = "all"


@dataclasses.dataclass(frozen=True)
class Point:
    """Coordinates in decimal degrees."""

    lat: float
    lon: float


@dataclasses.dataclass(frozen=True)
class YearRecord:
    """Yield of one year. The flag tells copied, adjusted or discarded records."""

    year: int
    yield_t_ha: float | None
    harvested_ha: float | None
    flag: str


@dataclasses.dataclass(frozen=True)
class CropRecord:
    """What is known about one crop in a municipality.

    Attributes:
        history: One record per reported year.
        quality: Label for the reliability of the history.
        relative_yield: Mean yield against the national one, by period.
        suitability_pct: Percentage of the territory in each official class.
    """

    history: tuple[YearRecord, ...]
    quality: str
    relative_yield: Mapping[str, float]
    suitability_pct: Mapping[str, float] | None

    @property
    def has_yields(self) -> bool:
        return any(r.yield_t_ha is not None for r in self.history)


@dataclasses.dataclass(frozen=True)
class Municipality:
    """Fixed attributes, climate summary and crops of a municipality."""

    code: str
    name: str
    department: str
    location: Point
    elevation_m: int | None
    monthly_rainfall_mm: tuple[int, ...] | None
    warming_c_per_decade: float | None
    crops: Mapping[str, CropRecord]

    def grows(self, crop: Crop) -> bool:
        """Tells whether there is any yield record of the crop."""
        return crop in self.crops and self.crops[crop].has_yields


@dataclasses.dataclass(frozen=True)
class SourceInfo:
    """External source and the date of its last download."""

    id: str
    url: str
    downloaded_on: str


@dataclasses.dataclass(frozen=True)
class CropValidation:
    """Results of the validation of one crop.

    Attributes:
        zone_supported: Whether the validation supports classifying zones.
        level_supported: Whether it also supports the exact yield level.
        held_out_municipality: Accuracy in municipalities not seen in training.
        held_out_department: Accuracy in departments not seen in training.
        climate_contribution: Change in R² when climate is added.
        national_yield: National yield in t/ha, by period.
        tercile_cuts: Cuts between low, medium and high zones, by period.
    """

    zone_supported: bool
    level_supported: bool
    held_out_municipality: Mapping[str, float]
    held_out_department: Mapping[str, float]
    climate_contribution: Mapping[str, float]
    national_yield: Mapping[str, float]
    tercile_cuts: Mapping[str, tuple[float, float]]


@dataclasses.dataclass(frozen=True)
class Metadata:
    """Parameters and validation results shared by every query."""

    crops: Mapping[str, CropValidation]
    neighbors: int
    max_distance_km: float
    lapse_rate_c_per_km: float
    trend_years: int
    first_climate_year: int
    first_year: int
    last_year: int
    last_year_old_series: int
    sources: tuple[SourceInfo, ...]
    outline: tuple[tuple[tuple[float, float], ...], ...]


@dataclasses.dataclass(frozen=True)
class Dataset:
    """Everything the backend needs, in memory."""

    municipalities: tuple[Municipality, ...]
    metadata: Metadata
