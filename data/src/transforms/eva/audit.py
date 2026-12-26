"""Audit the yield records: copied values, uniform adjustments and outliers."""

import numpy as np
import pandas as pd

from src.config import units

_FACTOR_TOLERANCE = 0.01
_PUBLISHED_DECIMALS = 2
# Count a year as adjusted from this percentage of municipalities with the same
# factor.
ADJUSTMENT_THRESHOLD_PCT = 30.0
# Mark a record as an outlier below this share of the lower of its two
# neighbors.
_OUTLIER_RATIO = 0.3


def pair_years(records: pd.DataFrame) -> pd.DataFrame:
    """Pair each record with the one of the immediately preceding year.

    Args:
        records: Valid records.

    Returns:
        Pairs with the change factor and flags for repeated values.
    """
    columns = [
        "crop",
        "code",
        "year",
        "yield_t_ha",
        "harvested_ha",
        "production_t",
    ]
    previous = records[columns].assign(year=records["year"] + 1)
    pairs = records[columns].merge(
        previous, on=["crop", "code", "year"], suffixes=("", "_prev")
    )
    pairs["factor"] = pairs["yield_t_ha"] / pairs["yield_t_ha_prev"]
    pairs["repeats_yield"] = pairs["yield_t_ha"].round(
        _PUBLISHED_DECIMALS
    ) == pairs["yield_t_ha_prev"].round(_PUBLISHED_DECIMALS)
    pairs["repeats_all"] = (
        pairs["harvested_ha"] == pairs["harvested_ha_prev"]
    ) & (pairs["production_t"] == pairs["production_t_prev"])
    median = pairs.groupby(["crop", "year"])["factor"].transform("median")
    pairs["same_factor"] = (
        pairs["factor"] / median - 1
    ).abs() <= _FACTOR_TOLERANCE
    return pairs


def find_flags(
    records: pd.DataFrame, adjusted_years: tuple[int, ...]
) -> dict[tuple[str, int], str]:
    """Find the yields that are not an own figure of their year.

    Args:
        records: Valid records of one crop.
        adjusted_years: Years with a uniform adjustment.

    Returns:
        "copied" or "adjusted", by code and year of those records.
    """
    changes = pair_years(records).set_index(["code", "year"])
    is_adjusted = changes["same_factor"] & changes.index.isin(
        adjusted_years, level="year"
    )
    return {
        **dict.fromkeys(changes.index[is_adjusted], "adjusted"),
        **dict.fromkeys(changes.index[changes["repeats_yield"]], "copied"),
    }


def summarize_by_year(records: pd.DataFrame) -> pd.DataFrame:
    """Summarize the changes of each year against the previous one.

    Args:
        records: Valid records.

    Returns:
        One row per crop and year.
    """
    rows = []
    for (crop, year), g in pair_years(records).groupby(["crop", "year"]):
        rows.append({
            "crop": crop,
            "year": year,
            "n_pairs": len(g),
            "pct_repeats_yield": units.PERCENT * g["repeats_yield"].mean(),
            "pct_repeats_all": units.PERCENT * g["repeats_all"].mean(),
            "median_factor": g["factor"].median(),
            "pct_same_factor": units.PERCENT * g["same_factor"].mean(),
            "previous_year_correlation": np.corrcoef(
                g["yield_t_ha"], g["yield_t_ha_prev"]
            )[0, 1],
        })
    table = pd.DataFrame(rows)
    # Require a factor other than 1: repeating the value is also "the same
    # factor", but not an adjustment.
    table["uniform_adjustment"] = (
        table["pct_same_factor"] >= ADJUSTMENT_THRESHOLD_PCT
    ) & ((table["median_factor"] - 1).abs() > _FACTOR_TOLERANCE)
    return table


def find_outliers(records: pd.DataFrame) -> pd.DataFrame:
    """Find records far below both the previous and the next year.

    They may be typing errors or bad harvests: they are listed, not discarded.

    Args:
        records: Valid records.

    Returns:
        The outliers with their neighboring years.
    """
    columns = ["crop", "code", "year", "yield_t_ha"]
    table = records[columns]
    for name, step in (("yield_prev", 1), ("yield_next", -1)):
        neighbor = records[columns].assign(year=records["year"] + step)
        table = table.merge(
            neighbor.rename(columns={"yield_t_ha": name}), on=columns[:3]
        )
    table["ratio"] = table["yield_t_ha"] / table[
        ["yield_prev", "yield_next"]
    ].min(axis=1)
    return table[table["ratio"] <= _OUTLIER_RATIO].reset_index(drop=True)
