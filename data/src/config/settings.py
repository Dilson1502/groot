"""Project paths and constants. No other module defines paths of its own."""

import dataclasses
import os
import pathlib

COFFEE = "coffee"
COCOA = "cocoa"
CROPS = (COFFEE, COCOA)

# The last year is not fixed here: it comes from the data (`io.readers.eva.last_complete_year`).
FIRST_CLIMATE_YEAR = 1991
# Anomaly baseline: earlier than the whole yield series.
CLIMATE_BASELINE = (1991, 2006)
FIRST_TEST_YEAR = 2013
# The reporting system changed in 2019, which splits the yield series in two.
LAST_YEAR_OLD_SERIES = 2018

MAX_YIELD_T_HA = 3.0
KG_PER_BAG = 60
SEED = 20240501
# One core stays free so the computer remains usable.
WORKERS = max(1, (os.cpu_count() or 2) - 1)


@dataclasses.dataclass(frozen=True)
class Paths:
    """Folders of the data project.

    Attributes:
        storage: Raw and intermediate data. Not tracked by Git.
        delivery: Folder that receives the result tables and the report.
    """

    storage: pathlib.Path
    delivery: pathlib.Path

    @property
    def raw(self) -> pathlib.Path:
        return self.storage / "raw"

    @property
    def interim(self) -> pathlib.Path:
        return self.storage / "interim"

    @property
    def results(self) -> pathlib.Path:
        return self.delivery / "resultados"

    @property
    def report(self) -> pathlib.Path:
        return self.delivery / "RESULTADOS.md"

    def create(self) -> None:
        """Creates the output folders that are missing."""
        for folder in (self.raw, self.interim, self.results):
            folder.mkdir(parents=True, exist_ok=True)


def default_paths() -> Paths:
    """Reads STORAGE_DIR and DELIVERY_DIR; by default, uses the folders of the repository."""
    project = pathlib.Path(__file__).resolve().parents[2]
    return Paths(
        storage=pathlib.Path(os.environ.get("STORAGE_DIR", project / "storage")),
        delivery=pathlib.Path(os.environ.get("DELIVERY_DIR", project.parent)))


def database_url() -> str:
    """Address of Postgres, with the credentials. There is no default on purpose."""
    return os.environ["DATABASE_URL"]


def flag(name: str) -> bool:
    """Reads an on/off environment variable, such as FORCE=1."""
    return os.environ.get(name, "0") == "1"
