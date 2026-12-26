"""Small dataset shared by the tests."""

import datetime

from fastapi import testclient
import pytest

from src.api import application
from src.io.schemas import dataset

_SQUARE = (((-80, -5), (-66, -5), (-66, 13), (-80, 13), (-80, -5)),)
_ACCURACY = {
    "r2": -0.1,
    "spearman": 0.4,
    "spearman_ci_low": 0.2,
    "spearman_ci_high": 0.5,
}

_COMPARISON = dataset.ComparisonTest(
    favorite_supported=True,
    floor_supported=True,
    ceiling_supported=False,
    score=64,
    ci_low=58,
    ci_high=70,
    last_yield_score=61,
    odds=(
        dataset.ComparisonOdds(0, 52, 5, "tied"),
        dataset.ComparisonOdds(40, 75, 2, "clear"),
    ),
)


def _municipality(i: int) -> dataset.Municipality:
    """One of ten municipalities in a row, with growing relative yields."""
    record = dataset.CropRecord(
        history=(
            dataset.YearRecord(2019, None, None, "no_harvest"),
            dataset.YearRecord(2020, 1.0, 10, ""),
        ),
        quality="insufficient",
        relative_yield={"old": 0.8, "new": 1.2, "all": 0.5 + i * 0.1},
        suitability_pct=None,
    )
    return dataset.Municipality(
        code=f"0500{i}",
        name=f"M{i}",
        department="X",
        location=dataset.Point(5 + i * 0.05, -75),
        elevation_m=1500 + i,
        monthly_rainfall_mm=(100,) * 12,
        warming_c_per_decade=0.24,
        crops={"coffee": record},
        forecasts={
            "coffee": (
                dataset.YieldForecast(
                    2026, 0.8, 1, 1.1 + max(i - 4, 0) / 100, 1.2, 1.4
                ),
                dataset.YieldForecast(2027, 0.7, 0.9, 1.1, 1.3, 1.5),
            )
        },
    )


def _dataset(supported: bool) -> dataset.Dataset:
    validation = dataset.CropValidation(
        zone_supported=supported,
        level_supported=False,
        held_out_municipality=_ACCURACY,
        held_out_department=_ACCURACY,
        climate_contribution={"delta_r2": 0.0},
        national_yield={"old": 1, "new": 1.1, "all": 1},
        tercile_cuts=dict.fromkeys(("old", "new", "all"), (0.9, 1)),
        forecast=dataset.ForecastValidation(
            years=(
                dataset.ForecastYear(2026, 10, 79, 48, 2019, 60, _COMPARISON),
                dataset.ForecastYear(2027, 8, 78, 47, 2020, 57, None),
            ),
            r2_previous_year=0.2,
            r2_model=0.3,
            ci_low=0.05,
            ci_high=0.2,
        ),
    )
    return dataset.Dataset(
        municipalities=tuple(map(_municipality, range(10))),
        metadata=dataset.Metadata(
            crops={"coffee": validation},
            neighbors=10,
            max_distance_km=30,
            lapse_rate_c_per_km=6,
            trend_years=25,
            first_climate_year=1991,
            first_year=2007,
            last_year=2025,
            last_year_old_series=2018,
            sources=(dataset.SourceInfo("eva_old", "https://x", "2026-01-01"),),
            outline=_SQUARE,
        ),
    )


class FakeSource:
    """Source in memory that counts its full reads."""

    def __init__(self) -> None:
        self.available = True
        self.reads = 0
        self.publish(supported=True)

    def publish(self, supported: bool) -> None:
        """Publishes a new dataset, as the pipeline does."""
        self._content = _dataset(supported)
        self._version = datetime.datetime.now()

    def version(self) -> datetime.datetime:
        if not self.available:
            raise dataset.DatasetUnavailableError("down")
        return self._version

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        self.reads += 1
        return self.version(), self._content


@pytest.fixture(name="source")
def _source() -> FakeSource:
    return FakeSource()


@pytest.fixture(name="client")
def _client(source: FakeSource) -> testclient.TestClient:
    return testclient.TestClient(
        application.create_app(source), raise_server_exceptions=False
    )
