"""Connect Alembic to Postgres and run the pending migrations."""

import logging.config
import os

from alembic import context
import sqlalchemy
from sqlalchemy import engine

# Use any number, as long as it is always the same.
_LOCK_ID = 7_305_114
_DATABASE_URL = "DATABASE_URL"
_DRIVER = "postgresql+psycopg"


def _read_url() -> engine.URL:
    """Read DATABASE_URL. There is no default on purpose.

    Returns:
        The address, for the driver that is installed.

    Raises:
        KeyError: If DATABASE_URL is not set.
    """
    url = engine.make_url(os.environ[_DATABASE_URL])
    return url.set(drivername=_DRIVER)


def _run_migrations() -> None:
    """Run every pending migration in one transaction.

    When one fails, the database stays as it was.
    """
    connectable = sqlalchemy.create_engine(
        _read_url(), poolclass=sqlalchemy.NullPool
    )
    with connectable.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            # Make a second run wait: both would apply the same migration.
            context.execute(f"SELECT pg_advisory_xact_lock({_LOCK_ID})")
            context.run_migrations()


if context.config.config_file_name:
    logging.config.fileConfig(
        context.config.config_file_name, disable_existing_loggers=False
    )
_run_migrations()
