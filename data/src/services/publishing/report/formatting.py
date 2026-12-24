"""Numbers, tables and selections shared by the report sections."""

from collections.abc import Iterable

import pandas as pd


def number(value: float, decimals: int = 2) -> str:
    """Formats a number with a decimal point and without "-0.00".

    Args:
        value: Number to format.
        decimals: Digits after the decimal point.

    Returns:
        The formatted number.
    """
    text = f"{value:.{decimals}f}"
    return text.lstrip("-") if float(text) == 0 else text


def with_interval(
    row: pd.Series, value: str = "delta_r2", prefix: str = "", decimals: int = 3
) -> str:
    """Formats a value followed by its 95% interval.

    Args:
        row: Row with the value and the ends of its interval.
        value: Column of the value.
        prefix: Prefix of the `ci_low` and `ci_high` columns.
        decimals: Digits after the decimal point.

    Returns:
        Text such as "0.080 (95% CI: 0.014 to 0.172)".
    """
    low = number(row[f"{prefix}ci_low"], decimals)
    high = number(row[f"{prefix}ci_high"], decimals)
    return f"{number(row[value], decimals)} (95% CI: {low} to {high})"


def rank_with_interval(row: pd.Series) -> str:
    """Formats the Spearman correlation of a row with its interval.

    Args:
        row: Row of the location validation table.

    Returns:
        The correlation and its 95% interval.
    """
    return with_interval(row, "spearman", "spearman_", decimals=2)


def reading(row: pd.Series) -> str:
    """Draws the conclusion that the interval allows, without going further.

    Args:
        row: Row with the ends of the interval of a change.

    Returns:
        "improves", "worsens" or "not distinguishable from zero".
    """
    if row["ci_low"] > 0:
        return "improves"
    if row["ci_high"] < 0:
        return "worsens"
    return "not distinguishable from zero"


def markdown_table(
    headers: Iterable[str], rows: Iterable[Iterable[object]]
) -> str:
    """Builds a Markdown table.

    Args:
        headers: Titles of the columns.
        rows: Cells of each row.

    Returns:
        The lines of the table.
    """
    titles = list(headers)
    lines = [titles, ["---"] * len(titles), *rows]
    return "\n".join(
        "| " + " | ".join(str(cell) for cell in line) + " |" for line in lines
    )


def select(table: pd.DataFrame, **conditions: object) -> pd.DataFrame:
    """Keeps the rows whose columns equal the given values.

    Args:
        table: Table to filter.
        **conditions: Expected value of each column.

    Returns:
        The matching rows.
    """
    for column, value in conditions.items():
        table = table[table[column] == value]
    return table
