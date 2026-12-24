"""Writes the result tables with a stable format between runs."""

import logging
import pathlib

import pandas as pd

from src.io.schemas import output_contract

_LOG = logging.getLogger(__name__)


class ResultTableWriter:
    """Publishes each table under the name and format fixed by the contract."""

    def __init__(self, folder: pathlib.Path):
        self._folder = folder

    def path(self, name: str) -> pathlib.Path:
        """File where a table is published."""
        return self._folder / output_contract.FILES[name]

    def write(self, tables: dict[str, pd.DataFrame]) -> None:
        """Writes CSV files (UTF-8, decimal point) or Parquet files."""
        for name, table in tables.items():
            path, published = self.path(name), output_contract.publish(table)
            if path.suffix == ".parquet":
                published.to_parquet(path, index=False)
            else:
                published.to_csv(
                    path, index=False, encoding="utf-8", float_format="%.6g",
                    lineterminator="\n")
            _LOG.info("  %s: %d rows", path.name, len(table))
