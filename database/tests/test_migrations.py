"""Test the migrations on a database of their own, dropped at the end."""

from collections.abc import Iterator
import os
import pathlib

from alembic import command
from alembic import config
from alembic import script
import psycopg
import pytest
from sqlalchemy import engine

_CONFIG = pathlib.Path(__file__).parents[1] / "alembic.ini"
_DATABASE_URL = "DATABASE_URL"
_DATABASE = "migrations_test"
_DROP = f"DROP DATABASE IF EXISTS {_DATABASE} WITH (FORCE)"
_TABLES = {
    "comparison_odds",
    "comparison_tests",
    "crop_periods",
    "crop_records",
    "crop_validation",
    "forecast_validation",
    "forecast_years",
    "location_accuracy",
    "monthly_rainfall",
    "municipalities",
    "publication",
    "relative_yields",
    "sources",
    "yearly_yields",
    "yield_forecasts",
}
_INSERT_SOURCE = (
    "INSERT INTO serving.sources VALUES (0, 'eva', 'https://x', '2026-01-01')"
)

_needs_database = pytest.mark.skipif(
    _DATABASE_URL not in os.environ, reason="there is no database"
)


@pytest.fixture(name="alembic_config")
def _alembic_config() -> config.Config:
    """Read the configuration of Alembic.

    Returns:
        The configuration.
    """
    return config.Config(_CONFIG)


@pytest.fixture(name="connection")
def _connection(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[psycopg.Connection]:
    """Create the database of the test and drop it at the end.

    Args:
        monkeypatch: Changes DATABASE_URL during the test.

    Yields:
        A connection to the database.
    """
    url = engine.make_url(os.environ[_DATABASE_URL])
    own_url = url.set(database=_DATABASE).render_as_string(hide_password=False)
    with psycopg.connect(os.environ[_DATABASE_URL], autocommit=True) as admin:
        admin.execute(_DROP)
        admin.execute(f"CREATE DATABASE {_DATABASE}")
        monkeypatch.setenv(_DATABASE_URL, own_url)
        with psycopg.connect(own_url, autocommit=True) as connection:
            yield connection
        admin.execute(_DROP)


def _list_table_names(connection: psycopg.Connection) -> set[str]:
    """List the tables that the backend reads.

    Args:
        connection: Open connection.

    Returns:
        Their names.
    """
    rows = connection.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'serving'"
    )
    return {name for (name,) in rows}


def test_the_history_has_a_single_end(alembic_config: config.Config) -> None:
    history = script.ScriptDirectory.from_config(alembic_config)
    assert len(history.get_heads()) == 1


@_needs_database
def test_every_migration_can_be_applied_undone_and_repeated(
    alembic_config: config.Config, connection: psycopg.Connection
) -> None:
    command.upgrade(alembic_config, "head")
    assert _list_table_names(connection) == _TABLES
    command.downgrade(alembic_config, "base")
    assert not _list_table_names(connection)
    command.upgrade(alembic_config, "head")
    assert _list_table_names(connection) == _TABLES


@_needs_database
def test_tables_older_than_the_migrations_keep_their_data(
    alembic_config: config.Config, connection: psycopg.Connection
) -> None:
    command.upgrade(alembic_config, "0001")
    connection.execute("DROP TABLE alembic_version")
    connection.execute(_INSERT_SOURCE)
    command.upgrade(alembic_config, "head")
    row = connection.execute("SELECT id FROM serving.sources").fetchone()
    assert row == ("eva",)
