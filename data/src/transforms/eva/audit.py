"""Audits the yield records: copied values, uniform adjustments and outliers."""

import numpy as np
import pandas as pd

_FACTOR_TOLERANCE = 0.01
_PUBLISHED_DECIMALS = 2
# From this percentage of municipalities with the same factor, the year counts
# as adjusted.
ADJUSTMENT_THRESHOLD_PCT = 30.0
# A record is an outlier when it is below this share of the lower of its two
# neighbors.
_OUTLIER_RATIO = 0.3


def yearly_changes(records: pd.DataFrame) -> pd.DataFrame:
    """Pairs each record with the one of the immediately preceding year.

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


def flags(
    records: pd.DataFrame, adjusted_years: tuple[int, ...]
) -> dict[tuple[str, int], str]:
    """Finds the yields that are not an own figure of their year.

    Args:
        records: Valid records of one crop.
        adjusted_years: Years with a uniform adjustment.

    Returns:
        "copied" or "adjusted", by code and year of those records.
    """
    changes = yearly_changes(records).set_index(["code", "year"])
    is_adjusted = changes["same_factor"] & changes.index.isin(
        adjusted_years, level="year"
    )
    return {
        **dict.fromkeys(changes.index[is_adjusted], "adjusted"),
        **dict.fromkeys(changes.index[changes["repeats_yield"]], "copied"),
    }


def by_year(records: pd.DataFrame) -> pd.DataFrame:
    """Summarizes the changes of each year against the previous one.

    Args:
        records: Valid records.

    Returns:
        One row per crop and year.
    """
    rows = []
    for (crop, year), g in yearly_changes(records).groupby(["crop", "year"]):
        rows.append({
            "crop": crop,
            "year": year,
            "n_pairs": len(g),
            "pct_repeats_yield": 100 * g["repeats_yield"].mean(),
            "pct_repeats_all": 100 * g["repeats_all"].mean(),
            "median_factor": g["factor"].median(),
            "pct_same_factor": 100 * g["same_factor"].mean(),
            "previous_year_correlation": np.corrcoef(
                g["yield_t_ha"], g["yield_t_ha_prev"]
            )[0, 1],
        })
    table = pd.DataFrame(rows)
    # Repeating the value is also "the same factor" (1): it is an adjustment
    # only when the factor is not 1.
    table["uniform_adjustment"] = (
        table["pct_same_factor"] >= ADJUSTMENT_THRESHOLD_PCT
    ) & ((table["median_factor"] - 1).abs() > _FACTOR_TOLERANCE)
    return table


def outliers(records: pd.DataFrame) -> pd.DataFrame:
    """Finds records far below both the previous and the next year.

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
