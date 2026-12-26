"""Define the output data: what the API returns."""

from collections.abc import Mapping
import dataclasses
import enum

from src.io.schemas import dataset


class Status(enum.StrEnum):
    """List the outcomes of an assessment."""

    CLASSIFIED = "classified"
    NOT_SUPPORTED = "not_supported"
    TOO_FAR = "too_far"
    INVALID_SITE = "invalid_site"


class YieldClass(enum.StrEnum):
    """List the positions of a zone among all the zones of the country."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclasses.dataclass(frozen=True)
class MunicipalitySummary:
    """Hold an entry of the municipality list.

    Attributes:
        code: Official five-digit code.
        name: Name.
        department: Department.
        lat: Latitude of the seat.
        lon: Longitude of the seat.
        elevation_m: Elevation of the seat, if known.
        crops: Crops with yield records.
        zone_classes: Class of the zone around the seat, by crop. It leaves out
            the crops whose zones cannot be classified.
    """

    code: str
    name: str
    department: str
    lat: float
    lon: float
    elevation_m: int | None
    crops: tuple[str, ...]
    zone_classes: Mapping[str, YieldClass]


@dataclasses.dataclass(frozen=True)
class NearbyMunicipality:
    """Hold a municipality and its distance to the site.

    Attributes:
        code: Official five-digit code.
        name: Name.
        department: Department.
        distance_km: Distance to its seat.
    """

    code: str
    name: str
    department: str
    distance_km: float


@dataclasses.dataclass(frozen=True)
class PeriodZone:
    """Hold the yield of the neighboring municipalities in one period.

    Attributes:
        yield_class: Position among the zones of the country.
        relative_yield: Mean against the national yield.
        mean_t_ha: Mean yield.
        low_t_ha: Lower end of the usual range.
        high_t_ha: Upper end of the usual range.
        national_t_ha: National yield.
    """

    yield_class: YieldClass
    relative_yield: float
    mean_t_ha: float
    low_t_ha: float
    high_t_ha: float
    national_t_ha: float


@dataclasses.dataclass(frozen=True)
class Warming:
    """Hold the observed temperature trend.

    Attributes:
        degrees_c: Degrees gained in the period.
        equivalent_m: Change of elevation that equals them.
        years: Length of the period.
    """

    degrees_c: float
    equivalent_m: int
    years: int


@dataclasses.dataclass(frozen=True)
class NeighborElevation:
    """Hold the range of elevations among the neighboring municipalities.

    Attributes:
        min_m: Lowest elevation.
        max_m: Highest elevation.
    """

    min_m: int
    max_m: int


@dataclasses.dataclass(frozen=True)
class SiteAssessment:
    """Hold what happened around a site, and its yield forecast.

    Attributes:
        crop: Crop assessed.
        site: Site assessed.
        status: Whether the zone is classified and, if not, why.
        municipality: The chosen municipality or, without a choice, the one
            with the nearest seat.
        nearest_with_crop: Nearest municipality with yield records of the crop.
        zone: Yield by period, only when the status is `classified`. A period
            without enough neighbors is null.
        neighbor_elevation: Elevations of the neighbors.
        monthly_rainfall_mm: Mean rainfall in the municipality.
        warming: Observed warming in the municipality.
        crop_record: What is known about the crop in the municipality.
        forecast: Yields predicted for the municipality, in order of year. It
            is empty when the last year has no yield there.
    """

    crop: dataset.Crop
    site: dataset.Point
    status: Status
    municipality: NearbyMunicipality
    nearest_with_crop: NearbyMunicipality
    zone: Mapping[str, PeriodZone | None] | None
    neighbor_elevation: NeighborElevation | None
    monthly_rainfall_mm: tuple[int, ...] | None
    warming: Warming | None
    crop_record: dataset.CropRecord | None
    forecast: tuple[dataset.YieldForecast, ...]


@dataclasses.dataclass(frozen=True)
class InvalidSite:
    """Hold why a site was rejected.

    Attributes:
        code: Reason.
        suggestion: Intended point, when it can be guessed.
        status: Always `invalid_site`.
    """

    code: str
    suggestion: dataset.Point | None
    status: Status = Status.INVALID_SITE


@dataclasses.dataclass(frozen=True)
class Health:
    """Hold the state of the service.

    Attributes:
        status: "ok" when the dataset can be read.
    """

    status: str
