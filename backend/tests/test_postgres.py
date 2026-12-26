"""Test the reader against the published database, if there is one."""

import os

import psycopg
import pytest

from src.io.readers import postgres
from src.io.schemas import dataset

_UNREACHABLE = "postgresql://nobody@127.0.0.1:1/none"
# Expect at least this many municipalities: Colombia has more than 1,100.
_MIN_MUNICIPALITIES = 1000
_PITALITO = "41551"
_MONTHS = 12


def test_an_unreachable_database_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(postgres, "_TIMEOUT_S", 1)
    with pytest.raises(dataset.DatasetUnavailableError):
        postgres.PostgresReader(_UNREACHABLE).read_version()


@pytest.mark.skipif(
    "DATABASE_URL" not in os.environ, reason="there is no database"
)
class TestPublishedDatabase:
    """Check the real data."""

    def test_reads_everything(self) -> None:
        version, data = (
            reader := postgres.PostgresReader(os.environ["DATABASE_URL"])
        ).read()
        assert version == reader.read_version()
        assert len(data.municipalities) > _MIN_MUNICIPALITIES
        assert set(data.metadata.crops) == set(dataset.Crop)
        assert all(
            set(c.tercile_cuts) == set(dataset.Period)
            for c in data.metadata.crops.values()
        )
        pitalito = next(m for m in data.municipalities if m.code == _PITALITO)
        assert pitalito.has_yields_of(dataset.Crop.COFFEE)
        assert dataset.Crop.COFFEE in pitalito.forecasts
        assert pitalito.monthly_rainfall_mm is not None
        assert len(pitalito.monthly_rainfall_mm) == _MONTHS

    def test_cannot_write(self) -> None:
        reader = postgres.PostgresReader(os.environ["DATABASE_URL"])
        with (
            pytest.raises(psycopg.errors.ReadOnlySqlTransaction),
            reader._borrow_connection() as connection,
        ):
            connection.execute("DELETE FROM publication")
