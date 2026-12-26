"""Share a small dataset among the tests."""

import datetime

from fastapi import testclient
import pytest

from src.api import application
from src.io.schemas import dataset

_NEIGHBORS = 10
_MONTHS = 12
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


def _create_municipality(i: int) -> dataset.Municipality:
    """Create one of ten municipalities in a row, with growing yields.

    Args:
        i: Position in the row.

    Returns:
        The municipality.
    """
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
        monthly_rainfall_mm=(100,) * _MONTHS,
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


def _create_dataset(supported: bool) -> dataset.Dataset:
    """Create the dataset of ten municipalities with coffee.

    Args:
        supported: Whether the validation supports classifying zones.

    Returns:
        The dataset.
    """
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
        municipalities=tuple(map(_create_municipality, range(_NEIGHBORS))),
        metadata=dataset.Metadata(
            crops={"coffee": validation},
            neighbors=_NEIGHBORS,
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
    """Serve a dataset in memory and count its full reads."""

    def __init__(self) -> None:
        """Publish the first dataset."""
        self.available = True
        self.reads = 0
        self.publish(supported=True)

    def publish(self, supported: bool) -> None:
        """Publish a new dataset, as the pipeline does.

        Args:
            supported: Whether its validation supports classifying zones.
        """
        self._content = _create_dataset(supported)
        self._version = datetime.datetime.now()

    def read_version(self) -> datetime.datetime:
        """Read the time of the last publication.

        Returns:
            The time.

        Raises:
            DatasetUnavailableError: If the source is not available.
        """
        if not self.available:
            raise dataset.DatasetUnavailableError("down")
        return self._version

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        """Read the dataset and count the read.

        Returns:
            The time of its publication and the dataset.
        """
        self.reads += 1
        return self.read_version(), self._content


@pytest.fixture(name="source")
def _source() -> FakeSource:
    """Create a source with its first dataset.

    Returns:
        The source.
    """
    return FakeSource()


@pytest.fixture(name="client")
def _client(source: FakeSource) -> testclient.TestClient:
    """Create a client of the API over the source of the test.

    Args:
        source: Source of the dataset.

    Returns:
        The client.
    """
    return testclient.TestClient(
        application.create_app(source), raise_server_exceptions=False
    )
