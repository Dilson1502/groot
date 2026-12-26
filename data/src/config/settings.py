"""Define the paths and the constants. No other module has paths of its own."""

import dataclasses
import os
import pathlib

COFFEE = "coffee"
COCOA = "cocoa"
CROPS = (COFFEE, COCOA)

# Find the last year in the data, not here: see
# `io.readers.eva.find_last_complete_year`.
FIRST_CLIMATE_YEAR = 1991
# Compare the anomalies with years earlier than the whole yield series.
CLIMATE_BASELINE = (1991, 2006)
FIRST_TEST_YEAR = 2013
# Split the yield series in two: the reporting system changed in 2019.
LAST_YEAR_OLD_SERIES = 2018

MAX_YIELD_T_HA = 3.0
KG_PER_BAG = 60
SEED = 20240501
# Leave one core free so the computer remains usable.
WORKERS = max(1, (os.cpu_count() or 2) - 1)


@dataclasses.dataclass(frozen=True)
class Paths:
    """Locate the folders of the data project.

    Attributes:
        storage: Raw and intermediate data. Not tracked by Git.
        delivery: Folder that receives the result tables and the documents.
    """

    storage: pathlib.Path
    delivery: pathlib.Path

    @property
    def raw(self) -> pathlib.Path:
        """Locate the folder of the downloaded files."""
        return self.storage / "raw"

    @property
    def interim(self) -> pathlib.Path:
        """Locate the folder of the intermediate files."""
        return self.storage / "interim"

    @property
    def prepared(self) -> pathlib.Path:
        """Locate the data that the preparation leaves."""
        return self.interim / "prepared.pkl"

    @property
    def predictions(self) -> pathlib.Path:
        """Locate the predictions that are kept between runs."""
        return self.interim / "predictions"

    @property
    def results(self) -> pathlib.Path:
        """Locate the folder of the result tables."""
        return self.delivery / "results"

    @property
    def report(self) -> pathlib.Path:
        """Locate the results report."""
        return self.delivery / "RESULTS.md"

    @property
    def research(self) -> pathlib.Path:
        """Locate the document of the research."""
        return self.delivery / "RESEARCH.md"

    def create(self) -> None:
        """Create the output folders that are missing."""
        for folder in (self.raw, self.interim, self.results):
            folder.mkdir(parents=True, exist_ok=True)


def find_paths() -> Paths:
    """Find the folders of the project.

    Reads STORAGE_DIR and DELIVERY_DIR; by default, uses the repository folders.

    Returns:
        The project folders.
    """
    project = pathlib.Path(__file__).resolve().parents[2]
    return Paths(
        storage=pathlib.Path(
            os.environ.get("STORAGE_DIR", project / "storage")
        ),
        delivery=pathlib.Path(
            os.environ.get("DELIVERY_DIR", project.parent / "docs")
        ),
    )


def read_database_url() -> str:
    """Read the address of Postgres. There is no default on purpose.

    Returns:
        Address with the credentials.

    Raises:
        KeyError: If DATABASE_URL is not set.
    """
    return os.environ["DATABASE_URL"]


def read_flag(name: str) -> bool:
    """Read an on/off environment variable, such as FORCE=1.

    Args:
        name: Name of the variable.

    Returns:
        True when its value is 1.
    """
    return os.environ.get(name, "0") == "1"
