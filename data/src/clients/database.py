"""Loads the processed data into Postgres."""

from collections.abc import Sequence
import dataclasses
import logging
import pathlib
from typing import TYPE_CHECKING

import psycopg
from psycopg import sql

from src.io.schemas import serving

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

_LOG = logging.getLogger(__name__)
_DEFINITION = pathlib.Path(serving.__file__).with_name("serving.sql")
_CONNECT_TIMEOUT_S = 10


class ServingDatabase:
    """Database schema that the backend reads.

    Attributes:
        name: Name for the log.
    """

    def __init__(self, url: str, schema: str = "serving") -> None:
        """Prepares the access, without connecting yet.

        Args:
            url: Address of Postgres, with the credentials.
            schema: Database schema that receives the tables.
        """
        self._url = url
        self._schema = sql.Identifier(schema)
        self.name = f"database schema {schema}"

    def exists(self) -> bool:
        """Tells whether a dataset has been published.

        Returns:
            True when the last table of the load exists.
        """
        with self._connect() as connection:
            query = sql.SQL("SELECT to_regclass({})").format(
                sql.Literal(self._table("publication").as_string(connection))
            )
            row = connection.execute(query).fetchone()
            return row is not None and row[0] is not None

    def replace(self, dataset: serving.ServingDataset) -> None:
        """Replaces every table in one transaction.

        Readers see the old data or the new, never a mix.

        Args:
            dataset: Rows of every table.
        """
        with self._connect() as connection:
            # Readers start with this table. Dropping it first makes them wait
            # their turn.
            connection.execute(
                sql.SQL("DROP TABLE IF EXISTS {}").format(
                    self._table("publication")
                )
            )
            connection.execute(
                sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(self._schema)
            )
            connection.execute(sql.SQL("CREATE SCHEMA {}").format(self._schema))
            connection.execute(
                sql.SQL("SET LOCAL search_path TO {}").format(self._schema)
            )
            connection.execute(_DEFINITION.read_text(encoding="utf-8"))
            for table in dataclasses.fields(dataset):
                rows = getattr(dataset, table.name)
                self._copy(connection, table.name, rows)
                _LOG.info("  %s: %d rows", table.name, len(rows))

    def _connect(self) -> psycopg.Connection:
        """Opens a connection.

        Returns:
            The connection.
        """
        return psycopg.connect(self._url, connect_timeout=_CONNECT_TIMEOUT_S)

    def _table(self, name: str) -> sql.Composed:
        """Quotes the full name of a table.

        Args:
            name: Name of the table.

        Returns:
            Its name with the schema.
        """
        return sql.SQL("{}.{}").format(self._schema, sql.Identifier(name))

    def _copy(
        self,
        connection: psycopg.Connection,
        name: str,
        rows: "Sequence[DataclassInstance]",
    ) -> None:
        """Loads the rows of a table.

        Args:
            connection: Open connection.
            name: Name of the table.
            rows: Dataclasses whose fields are the columns.
        """
        if not rows:
            return
        columns = [f.name for f in dataclasses.fields(rows[0])]
        statement = sql.SQL("COPY {} ({}) FROM STDIN").format(
            self._table(name), sql.SQL(", ").join(map(sql.Identifier, columns))
        )
        with connection.cursor() as cursor, cursor.copy(statement) as copy:
            for row in rows:
                copy.write_row([getattr(row, c) for c in columns])
