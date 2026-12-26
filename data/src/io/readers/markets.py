"""Read the Coffee Federation and World Bank spreadsheets."""

import datetime
import pathlib
import re
from typing import Any

import openpyxl
import pandas as pd

from src.config import settings
from src.io import raw_files


def _read_sheet(path: pathlib.Path, pattern: str) -> list[tuple[Any, ...]]:
    """Read the first sheet whose name contains a pattern.

    Args:
        path: Excel workbook.
        pattern: Regular expression of the name.

    Returns:
        Rows of the sheet.

    Raises:
        ValueError: If no sheet matches.
    """
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for sheet in book:
        if re.search(pattern, sheet.title, re.IGNORECASE):
            return list(sheet.iter_rows(values_only=True))
    raise ValueError(f"{path.name}: no sheet contains '{pattern}'")


def _find_monthly_series(rows: list[tuple[Any, ...]]) -> pd.Series:
    """Find the pairs of date and number in a sheet.

    Args:
        rows: Rows of the sheet.

    Returns:
        Values by month.
    """
    pairs = {}
    for row in rows:
        for i, value in enumerate(row[:-1]):
            if isinstance(value, datetime.datetime) and isinstance(
                row[i + 1], (int, float)
            ):
                pairs[pd.Period(value, "M")] = float(row[i + 1])
                break
    return pd.Series(pairs).sort_index()


def read_monthly_production_t(raw: pathlib.Path) -> pd.Series:
    """Read the production reported by the Coffee Federation.

    Args:
        raw: Raw data folder.

    Returns:
        Tons of green coffee by month.
    """
    thousand_bags = _find_monthly_series(
        _read_sheet(raw / raw_files.FEDERATION, "Producción mensual")
    )
    return thousand_bags * settings.KG_PER_BAG


def read_domestic_price(raw: pathlib.Path) -> pd.Series:
    """Read the domestic price of dry parchment coffee.

    Args:
        raw: Raw data folder.

    Returns:
        Pesos per load of 125 kg, by month.
    """
    return _find_monthly_series(
        _read_sheet(raw / raw_files.FEDERATION, "Precio Interno Mensual")
    )


def read_plantation_technology(raw: pathlib.Path) -> pd.DataFrame:
    """Read the coffee area by department, year and technology class.

    Args:
        raw: Raw data folder.

    Returns:
        Thousands of hectares, one row per combination.
    """
    rows = _read_sheet(raw / raw_files.FEDERATION, "tecnifi")
    start = next(i for i, r in enumerate(rows) if r and "Departamento" in r)
    classes, years = rows[start], rows[start + 1]
    current, blocks = None, {}
    for j in range(len(years)):
        if classes[j] and classes[j] != "Departamento":
            current = re.sub(r"\s*/\d+$", "", str(classes[j])).strip()
        found = re.match(r"(20\d\d)", str(years[j] or ""))
        if current and found:
            blocks[j] = (current, int(found.group(1)))
    name_column = classes.index("Departamento")
    records = [
        (str(row[name_column]).strip(), technology, year, float(row[j]))
        for row in rows[start + 2 :]
        if row[name_column]
        for j, (technology, year) in blocks.items()
        if isinstance(row[j], (int, float))
    ]
    return pd.DataFrame(
        records, columns=["department", "technology", "year", "thousand_ha"]
    )


def read_world_prices(raw: pathlib.Path) -> pd.DataFrame:
    """Read the prices of cocoa and arabica coffee (Pink Sheet).

    Args:
        raw: Raw data folder.

    Returns:
        USD per kg, with months as rows and crops as columns.
    """
    rows = _read_sheet(raw / raw_files.WORLD_PRICES, "Monthly Prices")
    start = next(i for i, r in enumerate(rows) if "Cocoa" in r)
    columns = {
        settings.COCOA: rows[start].index("Cocoa"),
        settings.COFFEE: rows[start].index("Coffee, Arabica"),
    }
    records = {}
    for row in rows[start + 1 :]:
        found = re.fullmatch(r"(\d{4})M(\d{2})", str(row[0] or ""))
        if found:
            month = pd.Period(
                year=int(found.group(1)), month=int(found.group(2)), freq="M"
            )
            records[month] = {
                c: row[j] if isinstance(row[j], (int, float)) else None
                for c, j in columns.items()
            }
    return pd.DataFrame.from_dict(records, orient="index").astype(float)
