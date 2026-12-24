"""National totals and their comparison with the Coffee Federation."""

import pandas as pd

from src.config import settings


def national_series(records: pd.DataFrame) -> pd.DataFrame:
    """Adds up the valid records of the country.

    Args:
        records: Valid records.

    Returns:
        One row per crop and year.
    """
    table = records.groupby(["crop", "year"], as_index=False).agg(
        production_t=("production_t", "sum"),
        harvested_ha=("harvested_ha", "sum"),
        municipalities=("code", "nunique"),
    )
    table["national_yield"] = table["production_t"] / table["harvested_ha"]
    table["million_bags"] = (
        table["production_t"] * 1000 / settings.KG_PER_BAG / 1e6
    )
    return table


def compare_with_federation(
    records: pd.DataFrame, monthly_t: pd.Series
) -> pd.DataFrame:
    """Compares the EVA coffee total with the Federation's.

    Args:
        records: Records before cleaning.
        monthly_t: Monthly production of the Federation, in tons.

    Returns:
        One row per year.
    """
    coffee = records[records["crop"] == settings.COFFEE]
    eva_t = coffee.groupby("year")["production_t"].sum()
    per_year = monthly_t.groupby(pd.PeriodIndex(monthly_t.index).year).agg([
        "sum",
        "count",
    ])
    complete = per_year.loc[per_year["count"] == 12, "sum"]
    table = pd.DataFrame({
        "eva_t": eva_t,
        "federation_t": complete.reindex(eva_t.index),
    })
    table["eva_federation_ratio"] = table["eva_t"] / table["federation_t"]
    return table.rename_axis("year").reset_index()


def expected_change(
    eva_t: pd.Series,
    monthly_t: pd.Series,
    first_matching_year: int,
    last_month: int = 12,
) -> pd.Series:
    """Expected national change of the EVA production against the previous year.

    Uses only what is known before the EVA of the year is published: the
    Federation's production of that year and the totals of the previous one.
    Before `first_matching_year` the two sources differ in level, so those years
    (training only) use the Federation's own change.

    Args:
        eva_t: EVA total by year.
        monthly_t: Monthly production of the Federation.
        first_matching_year: First year in which both sources agree.
        last_month: Last known month of the year; 12 uses the whole year.

    Returns:
        Expected change factor by year.
    """
    months = pd.PeriodIndex(monthly_t.index)
    year, month = months.year, months.month
    complete = monthly_t.groupby(year).sum()
    partial = (
        monthly_t[month <= last_month].groupby(year[month <= last_month]).sum()
    )
    growth = partial / partial.shift(1)
    # With the whole year, estimated = reported production of the year.
    estimated = complete.shift(1) * growth
    return (estimated / eva_t.reindex(complete.index).shift(1)).where(
        complete.index > first_matching_year, growth
    )
