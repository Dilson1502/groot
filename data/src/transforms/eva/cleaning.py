"""Separate usable yield records from the ones that are not."""

import numpy as np
import pandas as pd

from src.config import settings
from src.config import units
from src.io.schemas import eva

# Name the reasons to exclude a record.
NO_HARVEST = "no_harvest"
NO_PRODUCTION = "no_production"
# Mark departments and years with yields multiplied by ~10.
SCALE_ERROR = "scale_error"
ABOVE_MAXIMUM = "above_maximum"

# Set how many times a decimal-point error multiplies the value of the
# neighboring years, and how many municipalities of the department must show it
# at once.
_SCALE_RANGE = (6.0, 15.0)
_MIN_MUNICIPALITIES_WITH_SCALE_ERROR = 5


def flag_scale_jumps(records: pd.DataFrame) -> pd.Series:
    """Flag records multiplied by ~10 in the same department and year.

    A record is suspicious when it is 6 to 15 times the yield of the same
    municipality in both the previous and the next year. It is only flagged when
    several municipalities of the department jump at once: an isolated case may
    be real.

    Args:
        records: Records with crop, code, year and yield_t_ha.

    Returns:
        Boolean series with the index of `records`.
    """
    yields = records.set_index(["crop", "code", "year"])["yield_t_ha"]
    neighbors = pd.concat(
        [
            yields.reindex(
                pd.MultiIndex.from_arrays([
                    records["crop"],
                    records["code"],
                    records["year"] + step,
                ])
            ).reset_index(drop=True)
            for step in (-1, 1)
        ],
        axis=1,
    ).set_index(records.index)
    ratios = pd.concat(
        [
            records["yield_t_ha"] / neighbors.min(axis=1),
            records["yield_t_ha"] / neighbors.max(axis=1),
        ],
        axis=1,
    )
    low, high = _SCALE_RANGE
    suspicious = (ratios >= low).all(axis=1) & (ratios <= high).all(axis=1)
    in_group = suspicious.groupby([
        records["crop"],
        records["code"].str[: units.DEPARTMENT_DIGITS],
        records["year"],
    ]).transform("sum")
    return suspicious & (in_group >= _MIN_MUNICIPALITIES_WITH_SCALE_ERROR)


def clean(records: pd.DataFrame) -> eva.CleanedRecords:
    """Compute the yield in t/ha and set unusable records apart.

    Args:
        records: Records as published.

    Returns:
        Valid and excluded records.
    """
    records = records.copy()
    harvested = records["harvested_ha"].where(records["harvested_ha"] > 0)
    records["yield_t_ha"] = records["production_t"] / harvested
    # Sort the conditions by priority: np.select takes the first one that holds.
    records["reason"] = np.select(
        [
            ~(records["harvested_ha"] > 0),
            ~(records["production_t"] > 0),
            flag_scale_jumps(records),
            records["yield_t_ha"] > settings.MAX_YIELD_T_HA,
        ],
        [NO_HARVEST, NO_PRODUCTION, SCALE_ERROR, ABOVE_MAXIMUM],
        default="",
    )
    usable = records["reason"] == ""
    return eva.CleanedRecords(
        records[usable].drop(columns="reason").reset_index(drop=True),
        records[~usable].reset_index(drop=True),
    )
