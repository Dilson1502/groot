"""Test the load into Postgres, with a copy of the published tables."""

from collections.abc import Iterator
import dataclasses
import datetime
import os

import psycopg
from psycopg import sql
import pytest

from src.clients import database
from src.io.schemas import serving

_SCHEMA = "serving_test"
_DROP = "DROP SCHEMA IF EXISTS serving_test CASCADE"

pytestmark = pytest.mark.skipif(
    "DATABASE_URL" not in os.environ, reason="there is no database"
)


def _build_dataset(name: str = "A") -> serving.ServingDataset:
    """Build a dataset with at least one row in each table that is tested.

    Args:
        name: Name of the municipality.

    Returns:
        The dataset.
    """
    return serving.ServingDataset(
        municipalities=[
            serving.Municipality("05001", name, "X", 6.2, -75.5, None, 0.2)
        ],
        monthly_rainfall=[serving.MonthlyRainfall("05001", 1, 80)],
        crop_records=[
            serving.CropRecord("05001", "coffee", "good", 1, 2, 3, 4, 90)
        ],
        yearly_yields=[
            serving.YearlyYield(
                "05001", "coffee", 2020, None, None, "no_harvest"
            )
        ],
        relative_yields=[serving.RelativeYield("05001", "coffee", "old", 1.1)],
        crop_validation=[
            serving.CropValidation(
                "coffee", True, False, 0.3, 0.2, -0.1, -0.2, 0.1
            )
        ],
        location_accuracy=[
            serving.LocationAccuracy(
                "coffee",
                "department",
                0.1,
                0.1,
                0.1,
                0.1,
                0.1,
                0.1,
                0.1,
                0.1,
                0.1,
            )
        ],
        crop_periods=[serving.CropPeriod("coffee", "old", 1, 0.9, 1.1)],
        yield_forecasts=[
            serving.YieldForecast(
                "05001", "coffee", 2026, 0.8, 0.9, 1, 1.1, 1.3
            )
        ],
        forecast_validation=[
            serving.ForecastValidation(
                crop="coffee",
                r2_previous_year=0.2,
                r2_model=0.3,
                ci_low=0.05,
                ci_high=0.2,
            )
        ],
        forecast_years=[
            serving.ForecastYear("coffee", 2026, 10, 79, 48, 2019, 60)
        ],
        comparison_tests=[
            serving.ComparisonTest(
                "coffee", 2026, True, True, False, 64, 58, 70, 61
            )
        ],
        comparison_odds=[
            serving.ComparisonOdds("coffee", 2026, 0, 52, 5, "tied"),
            serving.ComparisonOdds("coffee", 2026, 40, 75, 2, "clear"),
        ],
        sources=[
            serving.Source(0, "eva", "https://x", datetime.date(2026, 1, 1))
        ],
        publication=[
            serving.Publication(10, 30, 6, 25, 1991, 2007, 2025, 2018, "[]")
        ],
    )


@pytest.fixture(name="connection")
def _connection() -> Iterator[psycopg.Connection]:
    """Create an empty copy of the tables, and delete it afterwards.

    Yields:
        An open connection.
    """
    with psycopg.connect(
        os.environ["DATABASE_URL"], autocommit=True
    ) as connection:
        connection.execute(_DROP)
        connection.execute("CREATE SCHEMA serving_test")
        for table in dataclasses.fields(serving.ServingDataset):
            connection.execute(
                sql.SQL(
                    "CREATE TABLE serving_test.{0} "
                    "(LIKE serving.{0} INCLUDING ALL)"
                ).format(sql.Identifier(table.name))
            )
        yield connection
        connection.execute(_DROP)


def _read_names(connection: psycopg.Connection) -> list[tuple[str]]:
    """Read the names of the municipalities that were loaded.

    Args:
        connection: Open connection.

    Returns:
        One row per municipality.
    """
    return connection.execute(
        "SELECT name FROM serving_test.municipalities"
    ).fetchall()


def test_replaces_the_previous_data(connection: psycopg.Connection) -> None:
    target = database.ServingDatabase(os.environ["DATABASE_URL"], _SCHEMA)
    assert not target.exists()
    target.replace(_build_dataset("A"))
    target.replace(_build_dataset("B"))
    assert target.exists()
    assert _read_names(connection) == [("B",)]


def test_a_failed_load_keeps_the_previous_data(
    connection: psycopg.Connection,
) -> None:
    target = database.ServingDatabase(os.environ["DATABASE_URL"], _SCHEMA)
    target.replace(_build_dataset("A"))
    broken = dataclasses.replace(
        _build_dataset("B"),
        monthly_rainfall=[serving.MonthlyRainfall("05001", 13, 80)],
    )
    with pytest.raises(psycopg.errors.CheckViolation):
        target.replace(broken)
    assert _read_names(connection) == [("A",)]
