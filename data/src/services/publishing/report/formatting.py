"""Numbers, tables and selections shared by the report sections."""

from collections.abc import Iterable

import pandas as pd

from src.config import settings

CROP_LABELS = {settings.COFFEE: "café", settings.COCOA: "cacao"}


def number(value: float, decimals: int = 2) -> str:
    """Number with a decimal point; avoids "-0.00"."""
    text = f"{value:.{decimals}f}"
    return text.lstrip("-") if float(text) == 0 else text


def with_interval(
    row: pd.Series, value: str = "delta_r2", prefix: str = "", decimals: int = 3
) -> str:
    """Value followed by its 95 % interval."""
    ends = (number(row[f"{prefix}{side}"], decimals) for side in ("ci_low", "ci_high"))
    return f"{number(row[value], decimals)} (IC 95 %: {' a '.join(ends)})"


def rank_with_interval(row: pd.Series) -> str:
    return with_interval(row, "spearman", "spearman_", decimals=2)


def reading(row: pd.Series) -> str:
    """Conclusion that the interval allows, without going further."""
    if row["ci_low"] > 0:
        return "mejora"
    return "empeora" if row["ci_high"] < 0 else "no se distingue de cero"


def markdown_table(headers: Iterable[str], rows: Iterable[Iterable[str]]) -> str:
    headers = list(headers)
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)


def select(table: pd.DataFrame, **conditions) -> pd.DataFrame:
    """Rows whose columns equal the given values."""
    for column, value in conditions.items():
        table = table[table[column] == value]
    return table
