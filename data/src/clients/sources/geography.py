"""Describe the geographic sources: elevation and country outline."""

from collections.abc import Iterable
import pathlib

from src.clients import http
from src.io import raw_files
from src.io.readers import municipalities
from src.io.schemas import downloads

_ELEVATION = "https://api.opentopodata.org/v1/srtm90m"
_OUTLINE = "https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json"


class Elevation:
    """Provide the SRTM elevation, with one request per second."""

    name = "SRTM elevation"
    essential = True
    threads = 1
    pause_s = 1.2
    _BATCH = 100

    def __init__(self, raw: pathlib.Path) -> None:
        """Create the source.

        Args:
            raw: Raw data folder, already with the municipalities.
        """
        self._raw = raw

    def list_tasks(self) -> Iterable[downloads.DownloadTask]:
        """List one file per group of municipalities.

        Yields:
            The files to download.
        """
        catalog = municipalities.read_catalog(self._raw)
        for i in range(0, len(catalog), self._BATCH):
            points = "|".join(
                f"{m['lat']},{m['lon']}" for m in catalog[i : i + self._BATCH]
            )
            yield downloads.DownloadTask(
                f"{raw_files.ELEVATION_DIR}/{i // self._BATCH:02d}.json",
                _ELEVATION,
                http.is_json,
                (("locations", points),),
                validity_params=("locations",),
            )


class CountryOutline:
    """Provide the outline of Colombia for the map (Natural Earth)."""

    name = "Natural Earth outline"
    essential = True
    threads = 1
    pause_s = 0.0

    def list_tasks(self) -> Iterable[downloads.DownloadTask]:
        """List the only file of the source.

        Yields:
            The files to download.
        """
        yield downloads.DownloadTask(raw_files.OUTLINE, _OUTLINE, http.is_json)
