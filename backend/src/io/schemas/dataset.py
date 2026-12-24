"""Input data: what the pipeline publishes for the backend."""

from collections.abc import Mapping
import dataclasses
import enum


class DatasetUnavailableError(Exception):
    """The database does not answer or the pipeline has not published yet."""


class Crop(enum.StrEnum):
    """Crops covered by the project."""

    COFFEE = "coffee"
    COCOA = "cocoa"


class Period(enum.StrEnum):
    """Groups of years, split when the reporting system changed."""

    OLD = "old"
    NEW = "new"
    ALL = "all"


@dataclasses.dataclass(frozen=True)
class Point:
    """Coordinates in decimal degrees.

    Attributes:
        lat: Latitude.
        lon: Longitude.
    """

    lat: float
    lon: float


@dataclasses.dataclass(frozen=True)
class YearRecord:
    """Yield of one year.

    Attributes:
        year: Year.
        yield_t_ha: Yield in t/ha, or None when the record was discarded.
        harvested_ha: Harvested area, or None when it was discarded.
        flag: Whether the record is copied, adjusted or discarded, and why.
    """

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
        """Whether any year has a yield."""
        return any(r.yield_t_ha is not None for r in self.history)


@dataclasses.dataclass(frozen=True)
class Municipality:
    """Fixed attributes, climate summary and crops of a municipality.

    Attributes:
        code: Official five-digit code.
        name: Name.
        department: Department.
        location: Coordinates of the seat.
        elevation_m: Elevation of the seat.
        monthly_rainfall_mm: Mean rainfall of each month.
        warming_c_per_decade: Trend of the temperature.
        crops: What is known about each crop.
    """

    code: str
    name: str
    department: str
    location: Point
    elevation_m: int | None
    monthly_rainfall_mm: tuple[int, ...] | None
    warming_c_per_decade: float | None
    crops: Mapping[str, CropRecord]

    def grows(self, crop: Crop) -> bool:
        """Tells whether there is any yield record of a crop.

        Args:
            crop: Crop.

        Returns:
            Whether there is one.
        """
        return crop in self.crops and self.crops[crop].has_yields


@dataclasses.dataclass(frozen=True)
class SourceInfo:
    """External source.

    Attributes:
        id: Identifier, which the frontend turns into a name.
        url: Page of the source.
        downloaded_on: Date of the last download.
    """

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
    """Parameters and validation results shared by every query.

    Attributes:
        crops: Validation of each crop.
        neighbors: Municipalities that define a zone.
        max_distance_km: Farthest nearest neighbor that can be classified.
        lapse_rate_c_per_km: Degrees lost per kilometer of elevation.
        trend_years: Years covered by the observed warming.
        first_climate_year: First year with climate.
        first_year: First year with yields.
        last_year: Last year with yields.
        last_year_old_series: Last year before the reporting system changed.
        sources: External sources.
        outline: Rings of [lon, lat] points of the country.
    """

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
    """Everything the backend needs, in memory.

    Attributes:
        municipalities: Every municipality.
        metadata: Parameters and validation results.
    """

    municipalities: tuple[Municipality, ...]
    metadata: Metadata
