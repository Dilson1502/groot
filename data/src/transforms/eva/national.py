"""Compute national totals and compare them with the Coffee Federation."""

import pandas as pd

from src.config import settings
from src.config import units


def compute_national_series(records: pd.DataFrame) -> pd.DataFrame:
    """Add up the valid records of the country.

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
    bags = table["production_t"] * units.KG_PER_T / settings.KG_PER_BAG
    table["million_bags"] = bags / units.MILLION
    return table


def compare_with_federation(
    records: pd.DataFrame, monthly_t: pd.Series
) -> pd.DataFrame:
    """Compare the EVA coffee total with the Federation's.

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
    complete = per_year.loc[per_year["count"] == units.MONTHS_PER_YEAR, "sum"]
    table = pd.DataFrame({
        "eva_t": eva_t,
        "federation_t": complete.reindex(eva_t.index),
    })
    table["eva_federation_ratio"] = table["eva_t"] / table["federation_t"]
    return table.rename_axis("year").reset_index()


def estimate_change(
    eva_t: pd.Series,
    monthly_t: pd.Series,
    first_matching_year: int,
    last_month: int = units.MONTHS_PER_YEAR,
) -> pd.Series:
    """Estimate the national change of the EVA production in a year.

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
    # Note that, with the whole year, this is the reported production of the
    # year.
    estimated = complete.shift(1) * growth
    return (estimated / eva_t.reindex(complete.index).shift(1)).where(
        complete.index > first_matching_year, growth
    )
