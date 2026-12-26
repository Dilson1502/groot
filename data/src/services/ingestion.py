"""Download every source into the raw folder."""

import logging

from src.clients import downloader
from src.clients import http
from src.clients.sources import catalog
from src.config import settings
from src.io import raw_files
from src.io.schemas import downloads
from src.io.writers import json_files

_LOG = logging.getLogger(__name__)


def download_all(
    paths: settings.Paths, refresh: bool = False
) -> downloads.DataVersion:
    """Complete the raw folder without repeating what is already there.

    Args:
        paths: Project folders.
        refresh: Whether to request again the sources that publish new versions.

    Returns:
        The version of the raw data.

    Raises:
        DownloadError: If an essential source fails. The others are only
            recorded.
    """
    paths.create()
    client = http.HttpClient()
    runner = downloader.Downloader(paths.raw, client, refresh)
    unavailable = {}
    for source in catalog.list_sources(paths.raw, client):
        try:
            runner.run(source)
        except http.DownloadError as error:
            if source.essential:
                raise
            _LOG.warning(
                "%s is not available; going on without it: %s",
                source.name,
                error,
            )
            unavailable[source.name] = str(error)
    json_files.write(
        paths.raw / raw_files.UNAVAILABLE_SOURCES, unavailable, indent=1
    )
    json_files.write(paths.raw / raw_files.STALE_FILES, runner.stale, indent=1)
    return runner.compute_version()
