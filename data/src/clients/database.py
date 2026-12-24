"""Loads the processed data into Postgres."""

from collections.abc import Sequence
import dataclasses
import logging
from typing import TYPE_CHECKING

import psycopg
from psycopg import sql

from src.io.schemas import serving

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

_LOG = logging.getLogger(__name__)
_CONNECT_TIMEOUT_S = 10


class ServingDatabase:
    """Database schema that the backend reads.

    Its tables are defined by the migrations, in the `database` folder.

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
            True when the publication has its row.

        Raises:
            psycopg.errors.UndefinedTable: If the migrations have not run.
        """
        with self._connect() as connection:
            query = sql.SQL("SELECT FROM {}").format(self._table("publication"))
            return connection.execute(query).fetchone() is not None

    def replace(self, dataset: serving.ServingDataset) -> None:
        """Replaces the rows of every table in one transaction.

        Readers see the old data or the new, never a mix.

        Args:
            dataset: Rows of every table.

        Raises:
            psycopg.errors.UndefinedTable: If the migrations have not run.
        """
        names = [table.name for table in dataclasses.fields(dataset)]
        # Tables are locked in this order. Readers start with the publication,
        # so locking it first makes them wait their turn.
        names.sort(key=lambda name: name != "publication")
        with self._connect() as connection:
            connection.execute(
                sql.SQL("TRUNCATE {}").format(
                    sql.SQL(", ").join(map(self._table, names))
                )
            )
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
