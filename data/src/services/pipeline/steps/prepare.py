"""Prepares the data and audits the yield records."""

from src.config import settings
from src.io.readers import source_data
from src.io.writers import prepared_data
from src.io.writers import result_tables
from src.services import preparation


def run(paths: settings.Paths) -> None:
    """Prepares the data and writes the audit tables.

    Args:
        paths: Project folders.
    """
    prepared = preparation.prepare(source_data.read(paths.raw))
    result_tables.ResultTableWriter(paths.results).write(prepared.audit)
    prepared_data.write(paths.prepared, prepared)
