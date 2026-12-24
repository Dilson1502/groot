"""Loads the processed data into Postgres."""

import dataclasses
import logging
import pathlib

import psycopg
from psycopg import sql

from src.io.schemas import serving

_LOG = logging.getLogger(__name__)
_DEFINITION = pathlib.Path(serving.__file__).with_name("serving.sql")
_CONNECT_TIMEOUT_S = 10


class ServingDatabase:
    """Database schema that the backend reads."""

    def __init__(self, url: str, schema: str = "serving"):
        self._url = url
        self._schema = sql.Identifier(schema)
        self.name = f"database schema {schema}"

    def exists(self) -> bool:
        """Tells whether a dataset has been published."""
        with self._connect() as connection:
            query = sql.SQL("SELECT to_regclass({})").format(
                sql.Literal(self._table("publication").as_string(connection)))
            return connection.execute(query).fetchone()[0] is not None

    def replace(self, dataset: serving.ServingDataset) -> None:
        """Replaces every table in one transaction: readers see the old data or the new."""
        with self._connect() as connection:
            # Readers start with this table. Dropping it first makes them wait their turn.
            connection.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(
                self._table("publication")))
            connection.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(self._schema))
            connection.execute(sql.SQL("CREATE SCHEMA {}").format(self._schema))
            connection.execute(
                sql.SQL("SET LOCAL search_path TO {}").format(self._schema))
            connection.execute(_DEFINITION.read_text(encoding="utf-8"))
            for table in dataclasses.fields(dataset):
                rows = getattr(dataset, table.name)
                self._copy(connection, table.name, rows)
                _LOG.info("  %s: %d rows", table.name, len(rows))

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self._url, connect_timeout=_CONNECT_TIMEOUT_S)

    def _table(self, name: str) -> sql.Composed:
        return sql.SQL("{}.{}").format(self._schema, sql.Identifier(name))

    def _copy(self, connection: psycopg.Connection, name: str, rows: list) -> None:
        if not rows:
            return
        columns = [f.name for f in dataclasses.fields(rows[0])]
        statement = sql.SQL("COPY {} ({}) FROM STDIN").format(
            self._table(name), sql.SQL(", ").join(map(sql.Identifier, columns)))
        with connection.cursor() as cursor, cursor.copy(statement) as copy:
            for row in rows:
                copy.write_row([getattr(row, c) for c in columns])
