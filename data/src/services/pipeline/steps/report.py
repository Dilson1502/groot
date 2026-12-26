"""Writes the report and the document of the research."""

from src.config import settings
from src.io.readers import result_tables
from src.services.publishing.report import writer


def run(paths: settings.Paths) -> None:
    """Writes both documents from the delivered tables.

    Args:
        paths: Project folders.
    """
    writer.write(paths, result_tables.read_all(paths.results))
