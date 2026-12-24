"""Writes the result tables with a stable format between runs."""

from collections.abc import Mapping
import logging
import pathlib

import pandas as pd

from src.io.schemas import result_files

_LOG = logging.getLogger(__name__)


class ResultTableWriter:
    """Writes each table under the file name fixed in `result_files`."""

    def __init__(self, folder: pathlib.Path) -> None:
        """Creates the writer.

        Args:
            folder: Folder that receives the tables.
        """
        self._folder = folder

    def path(self, name: str) -> pathlib.Path:
        """Locates the file of a table.

        Args:
            name: Name of the table.

        Returns:
            The path of its file, which may not exist yet.
        """
        return self._folder / result_files.FILES[name]

    def write(self, tables: Mapping[str, pd.DataFrame]) -> None:
        """Writes CSV files (UTF-8, decimal point) or Parquet files.

        Args:
            tables: Tables to write, by name.
        """
        for name, table in tables.items():
            path = self.path(name)
            if path.suffix == ".parquet":
                table.to_parquet(path, index=False)
            else:
                table.to_csv(
                    path,
                    index=False,
                    encoding="utf-8",
                    float_format="%.6g",
                    lineterminator="\n",
                )
            _LOG.info("  %s: %d rows", path.name, len(table))
