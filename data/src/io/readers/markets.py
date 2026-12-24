"""Reads the Coffee Federation and World Bank spreadsheets."""

import datetime
import pathlib
import re

import openpyxl
import pandas as pd

from src.config import settings
from src.io import raw_files


def _sheet(path: pathlib.Path, pattern: str) -> list[tuple]:
    """Rows of the first sheet whose name contains the pattern."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for sheet in book:
        if re.search(pattern, sheet.title, re.IGNORECASE):
            return list(sheet.iter_rows(values_only=True))
    raise ValueError(f"{path.name}: no sheet contains '{pattern}'")


def _monthly_series(rows: list[tuple]) -> pd.Series:
    pairs = {}
    for row in rows:
        for i, value in enumerate(row[:-1]):
            if isinstance(value, datetime.datetime) and isinstance(row[i + 1], (int, float)):
                pairs[pd.Period(value, "M")] = float(row[i + 1])
                break
    return pd.Series(pairs).sort_index()


def read_monthly_production_t(raw: pathlib.Path) -> pd.Series:
    """Reported production in tons of green coffee, by month."""
    thousand_bags = _monthly_series(_sheet(raw / raw_files.FEDERATION, "Producción mensual"))
    return thousand_bags * settings.KG_PER_BAG


def read_domestic_price(raw: pathlib.Path) -> pd.Series:
    """Domestic price in pesos per 125 kg load of dry parchment coffee."""
    return _monthly_series(_sheet(raw / raw_files.FEDERATION, "Precio Interno Mensual"))


def read_plantation_technology(raw: pathlib.Path) -> pd.DataFrame:
    """Area by department, year and technology class, in thousands of hectares."""
    rows = _sheet(raw / raw_files.FEDERATION, "tecnifi")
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
        for row in rows[start + 2:]
        if row[name_column]
        for j, (technology, year) in blocks.items()
        if isinstance(row[j], (int, float))
    ]
    return pd.DataFrame(records, columns=["department", "technology", "year", "thousand_ha"])


def read_world_prices(raw: pathlib.Path) -> pd.DataFrame:
    """Monthly prices of cocoa and arabica coffee in USD/kg (Pink Sheet)."""
    rows = _sheet(raw / raw_files.WORLD_PRICES, "Monthly Prices")
    start = next(i for i, r in enumerate(rows) if "Cocoa" in r)
    columns = {settings.COCOA: rows[start].index("Cocoa"),
               settings.COFFEE: rows[start].index("Coffee, Arabica")}
    records = {}
    for row in rows[start + 1:]:
        found = re.fullmatch(r"(\d{4})M(\d{2})", str(row[0] or ""))
        if found:
            month = pd.Period(year=int(found.group(1)), month=int(found.group(2)), freq="M")
            records[month] = {
                c: row[j] if isinstance(row[j], (int, float)) else None
                for c, j in columns.items()}
    return pd.DataFrame.from_dict(records, orient="index").astype(float)
