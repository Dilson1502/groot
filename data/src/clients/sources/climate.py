"""Climate sources: NASA POWER, CHIRPS and the ONI index."""

from collections.abc import Iterable
import pathlib

from src.clients import http
from src.config import settings
from src.io import raw_files
from src.io.readers import eva
from src.io.readers import municipalities
from src.io.schemas import downloads

_POWER = "https://power.larc.nasa.gov/api/temporal/monthly/point"
_CHIRPS = (
    "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/latam/tifs/"
    "chirps-v3.0.{year}.{month:02d}.tif"
)
_ONI = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"


class NasaPower:
    """Monthly climate by point, up to the last yield year."""

    name = "NASA POWER"
    essential = True
    threads = 5
    pause_s = 0.0

    def __init__(self, raw: pathlib.Path) -> None:
        """Creates the source.

        Args:
            raw: Raw data folder, already with the EVA and the municipalities.
        """
        self._raw = raw

    def tasks(self) -> Iterable[downloads.DownloadTask]:
        """Lists one file per municipality.

        Yields:
            The files to download.
        """
        last_year = eva.last_complete_year(self._raw)
        for m in municipalities.read_catalog(self._raw):
            params = {
                "parameters": ",".join(raw_files.POWER_VARIABLES),
                "community": "AG",
                "format": "JSON",
                "longitude": str(m["lon"]),
                "latitude": str(m["lat"]),
                "start": str(settings.FIRST_CLIMATE_YEAR),
                "end": str(last_year),
            }
            yield downloads.DownloadTask(
                f"{raw_files.POWER_DIR}/{m['code']}.json",
                _POWER,
                http.is_json,
                tuple(params.items()),
                validity_params=("end", "latitude", "longitude"),
            )


class Chirps:
    """Monthly rainfall on a grid of about 5 km, up to the last yield year."""

    name = "CHIRPS v3"
    essential = False
    threads = 5
    pause_s = 0.0

    def __init__(self, raw: pathlib.Path) -> None:
        """Creates the source.

        Args:
            raw: Raw data folder, already with the EVA.
        """
        self._raw = raw

    def tasks(self) -> Iterable[downloads.DownloadTask]:
        """Lists one file per month.

        Yields:
            The files to download.
        """
        for year in range(
            settings.FIRST_CLIMATE_YEAR, eva.last_complete_year(self._raw) + 1
        ):
            for month in range(1, 13):
                yield downloads.DownloadTask(
                    f"{raw_files.CHIRPS_DIR}/{year}{month:02d}.tif",
                    _CHIRPS.format(year=year, month=month),
                    http.is_tiff,
                )


class OniIndex:
    """El Niño / La Niña index published by NOAA."""

    name = "NOAA ONI"
    essential = True
    threads = 1
    pause_s = 0.0

    def tasks(self) -> Iterable[downloads.DownloadTask]:
        """Lists the only file of the source.

        Yields:
            The files to download.
        """
        yield downloads.DownloadTask(
            raw_files.ONI, _ONI, http.is_text, refreshable=True
        )
