"""Define the rows of the database that the backend reads.

Each dataclass is a table of the `database` folder and its fields are the
columns, in order.
"""

import dataclasses
import datetime


@dataclasses.dataclass(frozen=True)
class Municipality:
    """Hold fixed attributes and temperature trend; `code` has five digits."""

    code: str
    name: str
    department: str
    lat: float
    lon: float
    elevation_m: int | None
    warming_c_per_decade: float | None


@dataclasses.dataclass(frozen=True)
class MonthlyRainfall:
    """Hold the mean rainfall of a calendar month."""

    code: str
    month: int
    rainfall_mm: int


@dataclasses.dataclass(frozen=True)
class CropRecord:
    """Hold the quality of the history and the suitability for a crop."""

    code: str
    crop: str
    quality: str
    suitability_high_pct: float | None
    suitability_medium_pct: float | None
    suitability_low_pct: float | None
    suitability_unsuitable_pct: float | None
    suitability_excluded_pct: float | None


@dataclasses.dataclass(frozen=True)
class YearlyYield:
    """Hold the yield of a year. Discarded records have a flag and no values."""

    code: str
    crop: str
    year: int
    yield_t_ha: float | None
    harvested_ha: int | None
    flag: str


@dataclasses.dataclass(frozen=True)
class RelativeYield:
    """Compare the mean yield of a municipality with the national one."""

    code: str
    crop: str
    period: str
    value: float


@dataclasses.dataclass(frozen=True)
class CropValidation:
    """Tell what the validation supports for a crop, and what climate adds."""

    crop: str
    zone_supported: bool
    level_supported: bool
    r2_without: float
    r2_with: float
    delta_r2: float
    ci_low: float
    ci_high: float


@dataclasses.dataclass(frozen=True)
class LocationAccuracy:
    """Measure the accuracy of the neighbors in places not seen in training."""

    crop: str
    held_out: str
    r2: float
    r2_ci_low: float
    r2_ci_high: float
    spearman: float
    spearman_ci_low: float
    spearman_ci_high: float
    low_tercile: float
    high_tercile: float
    pct_high_correct: float


@dataclasses.dataclass(frozen=True)
class CropPeriod:
    """Hold the national yield and the cuts between the zones of a period."""

    crop: str
    period: str
    national_yield_t_ha: float
    low_cut: float
    high_cut: float


@dataclasses.dataclass(frozen=True)
class YieldForecast:
    """Hold the yield predicted for a year without data, and its two ranges."""

    code: str
    crop: str
    year: int
    low_t_ha: float
    inner_low_t_ha: float
    yield_t_ha: float
    inner_high_t_ha: float
    high_t_ha: float


@dataclasses.dataclass(frozen=True)
class ForecastValidation:
    """Measure the central value of the next year, in past years.

    The interval is the one of the change in R² against repeating the previous
    year.
    """

    crop: str
    r2_previous_year: float
    r2_model: float
    ci_low: float
    ci_high: float


@dataclasses.dataclass(frozen=True)
class ForecastYear:
    """Tell how the ranges of a predicted year did in past years.

    They were made as many years ahead as those of `year`. The coverage is the
    percentage of yields that fell inside their range; the inner one is that of
    the narrow range. The worst year is that of the wide range.
    """

    crop: str
    year: int
    tested_years: int
    coverage_pct: float
    inner_coverage_pct: float
    worst_year: int
    worst_coverage_pct: float


@dataclasses.dataclass(frozen=True)
class ComparisonTest:
    """Tell what the forecast of a year can say about two municipalities.

    The score is the one of the municipality with the higher central value in
    past years: 100 per win, 50 per tie. Guessing gives 50. `last_yield_score`
    is that of choosing the one with the higher last known yield.
    """

    crop: str
    year: int
    favorite_supported: bool
    floor_supported: bool
    ceiling_supported: bool
    score: float
    ci_low: float
    ci_high: float
    last_yield_score: float


@dataclasses.dataclass(frozen=True)
class ComparisonOdds:
    """Tell how often the higher central value won, by size of the difference.

    `min_gap_pct` is the lower end of the group: the difference between the two
    central values, as a percentage of their mean.
    """

    crop: str
    year: int
    min_gap_pct: int
    win_pct: float
    tie_pct: float
    verdict: str


@dataclasses.dataclass(frozen=True)
class Source:
    """Describe an external source and the date of its last download."""

    position: int
    id: str
    url: str
    downloaded_on: datetime.date


@dataclasses.dataclass(frozen=True)
class Publication:
    """Hold, in a single row, the parameters shared by every query.

    `outline` has the rings of the country as JSON text. The database adds the
    time.
    """

    neighbors: int
    max_distance_km: float
    lapse_rate_c_per_km: float
    trend_years: int
    first_climate_year: int
    first_year: int
    last_year: int
    last_year_old_series: int
    outline: str


@dataclasses.dataclass(frozen=True)
class ServingDataset:
    """Hold every table. The fields are the table names, in loading order."""

    municipalities: list[Municipality]
    monthly_rainfall: list[MonthlyRainfall]
    crop_records: list[CropRecord]
    yearly_yields: list[YearlyYield]
    relative_yields: list[RelativeYield]
    crop_validation: list[CropValidation]
    location_accuracy: list[LocationAccuracy]
    crop_periods: list[CropPeriod]
    yield_forecasts: list[YieldForecast]
    forecast_validation: list[ForecastValidation]
    forecast_years: list[ForecastYear]
    comparison_tests: list[ComparisonTest]
    comparison_odds: list[ComparisonOdds]
    sources: list[Source]
    publication: list[Publication]
