"""Numbers, tables and selections shared by the report sections."""

from collections.abc import Iterable

import pandas as pd

from src.services.publishing.report import languages


def number(
    value: float,
    decimals: int = 2,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Formats a number, without "-0.00".

    Args:
        value: Number to format.
        decimals: Digits after the decimal mark.
        language: Language of the text.

    Returns:
        The formatted number.
    """
    text = f"{value:.{decimals}f}"
    return language.figure(text.lstrip("-") if float(text) == 0 else text)


def count(value: int, language: languages.Language = languages.ENGLISH) -> str:
    """Formats a count with a mark for the thousands.

    Args:
        value: Count.
        language: Language of the text.

    Returns:
        The formatted count.
    """
    return language.figure(f"{value:,}")


def with_interval(
    row: pd.Series,
    value: str = "delta_r2",
    prefix: str = "",
    decimals: int = 3,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Formats a value followed by its 95% interval.

    Args:
        row: Row with the value and the ends of its interval.
        value: Column of the value.
        prefix: Prefix of the `ci_low` and `ci_high` columns.
        decimals: Digits after the decimal mark.
        language: Language of the text.

    Returns:
        Text such as "0.080 (95% CI: 0.014 to 0.172)".
    """
    return language.say(
        "{value} (95% CI: {low} to {high})",
        value=number(row[value], decimals, language),
        low=number(row[f"{prefix}ci_low"], decimals, language),
        high=number(row[f"{prefix}ci_high"], decimals, language),
    )


def rank_with_interval(
    row: pd.Series, language: languages.Language = languages.ENGLISH
) -> str:
    """Formats the Spearman correlation of a row with its interval.

    Args:
        row: Row of the location validation table.
        language: Language of the text.

    Returns:
        The correlation and its 95% interval.
    """
    return with_interval(
        row, "spearman", "spearman_", decimals=2, language=language
    )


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
