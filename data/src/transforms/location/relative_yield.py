"""Compare the long-term yield of each municipality with the national one."""

import numpy as np
import pandas as pd

from src.config import settings
from src.transforms.eva import national
from src.transforms.location import distance

ALL, OLD, NEW = "all", "old", "new"
# Set the years of each period. "all" and "new" reach the last available year.
PERIODS = {
    ALL: (0, np.inf),
    OLD: (0, settings.LAST_YEAR_OLD_SERIES),
    NEW: (settings.LAST_YEAR_OLD_SERIES + 1, np.inf),
}
_MIN_YEARS = 3
_TERCILES = (1 / 3, 2 / 3)
_DECIMALS = 3


def compute_relative_yield(valid: pd.DataFrame) -> pd.DataFrame:
    """Divide each yield by the national one of its year.

    Args:
        valid: Valid records.

    Returns:
        The records with a `relative` column; 1 is the country average.
    """
    nation = national.compute_national_series(valid).set_index([
        "crop",
        "year",
    ])["national_yield"]
    keys = pd.MultiIndex.from_frame(valid[["crop", "year"]])
    return valid.assign(
        relative=valid["yield_t_ha"].to_numpy()
        / nation.reindex(keys).to_numpy()
    )


def average_by_municipality(
    relative: pd.DataFrame, crop: str, period: str
) -> pd.Series:
    """Average the relative yield of municipalities with enough data.

    Args:
        relative: Result of `compute_relative_yield`.
        crop: Crop.
        period: Key of `PERIODS`.

    Returns:
        Mean by code.
    """
    first, last = PERIODS[period]
    records = relative[
        (relative["crop"] == crop) & relative["year"].between(first, last)
    ]
    groups = records.groupby("code")["relative"]
    return groups.mean()[groups.size() >= _MIN_YEARS]


def find_tercile_cuts(
    municipalities: pd.DataFrame, means: pd.Series, neighbors: int
) -> list[float]:
    """Find the cuts between low, medium and high yield zones.

    They are computed on the mean of the neighbors of each municipality, leaving
    it out, which is the same calculation the backend does for any point.

    Args:
        municipalities: Catalog with coordinates.
        means: Mean relative yield by code.
        neighbors: Number of neighbors.

    Returns:
        The two cuts.
    """
    sites = municipalities.set_index("code").loc[means.index]
    km = distance.compute_distances_km(
        sites["lat"], sites["lon"], sites["lat"], sites["lon"]
    )
    np.fill_diagonal(km, np.inf)
    nearest = np.argsort(km, axis=1, kind="stable")[:, :neighbors]
    zones = means.to_numpy()[nearest].mean(axis=1)
    return [round(float(v), _DECIMALS) for v in np.quantile(zones, _TERCILES)]
