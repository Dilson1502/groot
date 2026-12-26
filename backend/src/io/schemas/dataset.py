"""Define the input data: what the pipeline publishes for the backend."""

from collections.abc import Mapping
import dataclasses
import enum


class DatasetUnavailableError(Exception):
    """Report that the database does not answer or has no publication yet."""


class Crop(enum.StrEnum):
    """List the crops covered by the project."""

    COFFEE = "coffee"
    COCOA = "cocoa"


class Period(enum.StrEnum):
    """List the groups of years, split when the reporting system changed."""

    OLD = "old"
    NEW = "new"
    ALL = "all"


@dataclasses.dataclass(frozen=True)
class Point:
    """Hold coordinates in decimal degrees.

    Attributes:
        lat: Latitude.
        lon: Longitude.
    """

    lat: float
    lon: float


@dataclasses.dataclass(frozen=True)
class YearRecord:
    """Hold the yield of one year.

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
    """Hold what is known about one crop in a municipality.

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
        """Tell whether any year has a yield."""
        return any(r.yield_t_ha is not None for r in self.history)


@dataclasses.dataclass(frozen=True)
class YieldForecast:
    """Hold the yield predicted for a year without data.

    Attributes:
        year: Predicted year.
        low_t_ha: Lower end of the wide range.
        inner_low_t_ha: Lower end of the narrow range.
        yield_t_ha: Central value.
        inner_high_t_ha: Upper end of the narrow range.
        high_t_ha: Upper end of the wide range.
    """

    year: int
    low_t_ha: float
    inner_low_t_ha: float
    yield_t_ha: float
    inner_high_t_ha: float
    high_t_ha: float


@dataclasses.dataclass(frozen=True)
class Municipality:
    """Hold the attributes, the climate summary and the crops of a municipality.

    Attributes:
        code: Official five-digit code.
        name: Name.
        department: Department.
        location: Coordinates of the seat.
        elevation_m: Elevation of the seat.
        monthly_rainfall_mm: Mean rainfall of each month.
        warming_c_per_decade: Trend of the temperature.
        crops: What is known about each crop.
        forecasts: Predicted yields of each crop reported in the last year, in
            order of year.
    """

    code: str
    name: str
    department: str
    location: Point
    elevation_m: int | None
    monthly_rainfall_mm: tuple[int, ...] | None
    warming_c_per_decade: float | None
    crops: Mapping[str, CropRecord]
    forecasts: Mapping[str, tuple[YieldForecast, ...]]

    def has_yields_of(self, crop: Crop) -> bool:
        """Tell whether there is any yield record of a crop.

        Args:
            crop: Crop.

        Returns:
            Whether there is one.
        """
        return crop in self.crops and self.crops[crop].has_yields


@dataclasses.dataclass(frozen=True)
class SourceInfo:
    """Hold the details of an external source.

    Attributes:
        id: Identifier, which the frontend turns into a name.
        url: Page of the source.
        downloaded_on: Date of the last download.
    """

    id: str
    url: str
    downloaded_on: str


@dataclasses.dataclass(frozen=True)
class ComparisonOdds:
    """Hold how often the higher central value won, by size of the difference.

    Attributes:
        min_gap_pct: Lower end of the group: difference between two central
            values, as a percentage of their mean.
        win_pct: Percentage of pairs of municipalities in which the one with
            the higher central value yielded more.
        tie_pct: Percentage of pairs that yielded the same.
        verdict: "clear", "slight" or "tied".
    """

    min_gap_pct: int
    win_pct: float
    tie_pct: float
    verdict: str


@dataclasses.dataclass(frozen=True)
class ComparisonTest:
    """Hold what a predicted year can tell about two municipalities.

    Attributes:
        favorite_supported: Whether the higher central value tells which one
            would yield more.
        floor_supported: Whether the higher lower limit tells which one has
            less risk.
        ceiling_supported: Whether the higher upper limit tells which one has
            more potential.
        score: Points of the higher central value in past years: 100 per win
            and 50 per tie. Guessing gives 50.
        ci_low: Lower end of the interval of the score.
        ci_high: Upper end of the interval of the score.
        last_yield_score: Points of choosing by the last known yield.
        odds: Results by size of the difference, from the smallest.
    """

    favorite_supported: bool
    floor_supported: bool
    ceiling_supported: bool
    score: float
    ci_low: float
    ci_high: float
    last_yield_score: float
    odds: tuple[ComparisonOdds, ...]


@dataclasses.dataclass(frozen=True)
class ForecastYear:
    """Hold how the ranges of a predicted year did in past years.

    Attributes:
        year: Predicted year. The test was made as many years ahead.
        tested_years: Past years of the test.
        coverage_pct: Percentage of yields inside the wide range in the test.
        inner_coverage_pct: Percentage inside the narrow range.
        worst_year: Year in which the wide range contained the fewest.
        worst_coverage_pct: Percentage that it contained in that year.
        comparison: Test of the comparison of municipalities, or None until the
            pipeline loads it.
    """

    year: int
    tested_years: int
    coverage_pct: float
    inner_coverage_pct: float
    worst_year: int
    worst_coverage_pct: float
    comparison: ComparisonTest | None


@dataclasses.dataclass(frozen=True)
class ForecastValidation:
    """Hold how the forecast of a crop did in past years.

    The figures of the central value are those of the next year.

    Attributes:
        years: Test of each predicted year, in order.
        r2_previous_year: R² of repeating the previous year.
        r2_model: R² of the forecast.
        ci_low: Lower end of the interval of the change in R².
        ci_high: Upper end of the interval of the change in R².
    """

    years: tuple[ForecastYear, ...]
    r2_previous_year: float
    r2_model: float
    ci_low: float
    ci_high: float


@dataclasses.dataclass(frozen=True)
class CropValidation:
    """Hold the results of the validation of one crop.

    Attributes:
        zone_supported: Whether the validation supports classifying zones.
        level_supported: Whether it also supports the exact yield level.
        held_out_municipality: Accuracy in municipalities not seen in training.
        held_out_department: Accuracy in departments not seen in training.
        climate_contribution: Change in R² when climate is added.
        national_yield: National yield in t/ha, by period.
        tercile_cuts: Cuts between low, medium and high zones, by period.
        forecast: Test of the forecast, or None until the pipeline loads it.
    """

    zone_supported: bool
    level_supported: bool
    held_out_municipality: Mapping[str, float]
    held_out_department: Mapping[str, float]
    climate_contribution: Mapping[str, float]
    national_yield: Mapping[str, float]
    tercile_cuts: Mapping[str, tuple[float, float]]
    forecast: ForecastValidation | None


@dataclasses.dataclass(frozen=True)
class Metadata:
    """Hold the parameters and validation results shared by every query.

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
    """Hold everything the backend needs, in memory.

    Attributes:
        municipalities: Every municipality.
        metadata: Parameters and validation results.
    """

    municipalities: tuple[Municipality, ...]
    metadata: Metadata
