"""Output data: what the API returns."""

import dataclasses
import enum
from collections.abc import Mapping

from src.io.schemas import dataset


class Status(enum.StrEnum):
    """Outcome of an assessment."""

    CLASSIFIED = "classified"
    NOT_SUPPORTED = "not_supported"
    TOO_FAR = "too_far"
    INVALID_SITE = "invalid_site"


class YieldClass(enum.StrEnum):
    """Position of a zone among all the zones of the country."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclasses.dataclass(frozen=True)
class MunicipalitySummary:
    """Entry of the municipality list. `crops` has the ones with yield records."""

    code: str
    name: str
    department: str
    lat: float
    lon: float
    crops: tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class NearbyMunicipality:
    """A municipality and its distance to the site."""

    code: str
    name: str
    department: str
    distance_km: float


@dataclasses.dataclass(frozen=True)
class PeriodZone:
    """Yield of the neighboring municipalities in one period."""

    yield_class: YieldClass
    relative_yield: float
    mean_t_ha: float
    low_t_ha: float
    high_t_ha: float
    national_t_ha: float


@dataclasses.dataclass(frozen=True)
class Warming:
    """Observed temperature trend and the change of elevation that equals it."""

    degrees_c: float
    equivalent_m: int
    years: int


@dataclasses.dataclass(frozen=True)
class NeighborElevation:
    """Lowest and highest elevation among the neighboring municipalities."""

    min_m: int
    max_m: int


@dataclasses.dataclass(frozen=True)
class SiteAssessment:
    """What happened around a site. It does not predict a harvest.

    Attributes:
        municipality: Municipality with the nearest seat.
        nearest_with_crop: Nearest municipality with yield records of the crop.
        zone: Yield by period, only when the status is `classified`. A period without
            enough neighbors is null.
        crop_record: What is known about the crop in the nearest municipality.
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


@dataclasses.dataclass(frozen=True)
class InvalidSite:
    """Why a site was rejected and, when it can be guessed, the intended point."""

    code: str
    suggestion: dataset.Point | None
    status: Status = Status.INVALID_SITE


@dataclasses.dataclass(frozen=True)
class Health:
    """State of the service."""

    status: str
