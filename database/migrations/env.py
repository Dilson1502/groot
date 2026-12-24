"""Connects Alembic to Postgres and runs the pending migrations."""

import logging.config
import os

from alembic import context
import sqlalchemy
from sqlalchemy import engine

# Any number, as long as it is always the same.
_LOCK_ID = 7_305_114


def _url() -> engine.URL:
    """Reads DATABASE_URL. There is no default on purpose.

    Returns:
        The address, for the driver that is installed.

    Raises:
        KeyError: If DATABASE_URL is not set.
    """
    url = engine.make_url(os.environ["DATABASE_URL"])
    return url.set(drivername="postgresql+psycopg")


def _run() -> None:
    """Runs every pending migration in one transaction.

    When one fails, the database stays as it was.
    """
    connectable = sqlalchemy.create_engine(
        _url(), poolclass=sqlalchemy.NullPool
    )
    with connectable.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            # Two runs at the same time would apply the same migration twice.
            context.execute(f"SELECT pg_advisory_xact_lock({_LOCK_ID})")
            context.run_migrations()


if context.config.config_file_name:
    logging.config.fileConfig(
        context.config.config_file_name, disable_existing_loggers=False
    )
_run()
