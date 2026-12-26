"""Loads the processed data into the database."""

from src.clients import database
from src.config import settings
from src.io.readers import prepared_data
from src.io.readers import result_tables
from src.services.publishing import serving_dataset


def run(paths: settings.Paths, target: database.ServingDatabase) -> None:
    """Replaces the data of the database.

    Args:
        paths: Project folders.
        target: Database that receives the processed data.
    """
    target.replace(
        serving_dataset.build(
            prepared_data.read(paths.prepared),
            result_tables.read_all(paths.results),
            paths.raw,
        )
    )
