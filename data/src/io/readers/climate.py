"""Read the climate sources into monthly cubes."""

import calendar
from collections.abc import Callable
from collections.abc import Iterator
from collections.abc import Sequence
import concurrent.futures
import json
import pathlib

import numpy as np
import pandas as pd
import rasterio
from rasterio import transform
from rasterio import windows

from src.config import settings
from src.config import units
from src.io import raw_files
from src.io.readers import raw_table
from src.io.schemas import climate

_MISSING = -999.0
_MONTHS = (
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
)
_CALENDAR_CROPS = {"Café": settings.COFFEE, "Cacao": settings.COCOA}
_SEASONS = (
    "DJF",
    "JFM",
    "FMA",
    "MAM",
    "AMJ",
    "MJJ",
    "JJA",
    "JAS",
    "ASO",
    "SON",
    "OND",
    "NDJ",
)


def _count_days_per_month(first_year: int, months: int) -> np.ndarray:
    """Count the days of consecutive months.

    Args:
        first_year: Year of the first month, which is January.
        months: Number of months.

    Returns:
        Days of each month.
    """
    return np.array([
        calendar.monthrange(first_year + year, month + 1)[1]
        for year, month in (
            divmod(i, units.MONTHS_PER_YEAR) for i in range(months)
        )
    ])


def _list_months_until(last_year: int) -> list[str]:
    """List the months of the analysis.

    Month 13 of NASA POWER, the yearly mean, is left out.

    Args:
        last_year: Last year to include.

    Returns:
        Months as YYYYMM.
    """
    return [
        f"{year}{month:02d}"
        for year in range(settings.FIRST_CLIMATE_YEAR, last_year + 1)
        for month in range(1, units.MONTHS_PER_YEAR + 1)
    ]


def _read_in_threads[T](
    read: Callable[[pathlib.Path], T], files: Sequence[pathlib.Path]
) -> Iterator[T]:
    """Read several files at once: most of the time is spent outside Python.

    Args:
        read: Function that reads one file.
        files: Files to read.

    Yields:
        What each file has, in their order.
    """
    with concurrent.futures.ThreadPoolExecutor(settings.WORKERS) as pool:
        yield from pool.map(read, files)


def _read_text(file: pathlib.Path) -> str:
    """Read a text file.

    Args:
        file: File.

    Returns:
        Its text.
    """
    return file.read_text(encoding="utf-8")


def read_power(raw: pathlib.Path, last_year: int) -> climate.MonthlyCube:
    """Read NASA POWER; rainfall is converted to mm per month.

    Args:
        raw: Raw data folder.
        last_year: Last year to include.

    Returns:
        Cube with every variable.
    """
    files = sorted((raw / raw_files.POWER_DIR).glob("*.json"))
    months = _list_months_until(last_year)
    variables = raw_files.POWER_VARIABLES
    values = np.empty((len(files), len(variables), len(months)))
    for i, text in enumerate(_read_in_threads(_read_text, files)):
        series = json.loads(text)["properties"]["parameter"]
        for j, variable in enumerate(variables):
            values[i, j] = [series[variable].get(m, _MISSING) for m in months]
    values[values == _MISSING] = np.nan
    values[:, variables.index("PRECTOTCORR")] *= _count_days_per_month(
        settings.FIRST_CLIMATE_YEAR, len(months)
    )
    return climate.MonthlyCube(
        tuple(f.stem for f in files),
        variables,
        settings.FIRST_CLIMATE_YEAR,
        values,
    )


def _read_pixels(
    file: pathlib.Path, lon: np.ndarray, lat: np.ndarray
) -> np.ndarray:
    """Read the pixel at each point, loading only the window around them.

    Args:
        file: TIFF image.
        lon: Longitude of each point.
        lat: Latitude of each point.

    Returns:
        Value at each point.
    """
    with rasterio.open(file) as image:
        row, column = (
            np.asarray(v, dtype=int)
            for v in transform.rowcol(image.transform, lon, lat)
        )
        window = windows.Window.from_slices(
            (int(row.min()), int(row.max()) + 1),
            (int(column.min()), int(column.max()) + 1),
        )
        pixels = image.read(1, window=window)
    return pixels[row - row.min(), column - column.min()].astype(float)


def read_chirps(
    raw: pathlib.Path, municipalities: pd.DataFrame, last_year: int
) -> climate.MonthlyCube:
    """Take the CHIRPS rainfall at the pixel of each municipal seat.

    Args:
        raw: Raw data folder.
        municipalities: Catalog with coordinates.
        last_year: Last year to include.

    Returns:
        Cube with a single variable.

    Raises:
        FileNotFoundError: If any month is missing.
    """
    files = [
        raw / raw_files.CHIRPS_DIR / f"{m}.tif"
        for m in _list_months_until(last_year)
    ]
    missing = sum(not f.exists() for f in files)
    if missing:
        raise FileNotFoundError(
            f"CHIRPS: {missing} of {len(files)} months are missing"
        )
    lon, lat = (
        municipalities["lon"].to_numpy(),
        municipalities["lat"].to_numpy(),
    )
    pixels = _read_in_threads(lambda file: _read_pixels(file, lon, lat), files)
    values = np.stack(list(pixels), axis=1)[:, None, :]
    values[values < 0] = np.nan
    return climate.MonthlyCube(
        tuple(municipalities["code"]),
        ("CHIRPS",),
        settings.FIRST_CLIMATE_YEAR,
        values,
    )


def read_oni(raw: pathlib.Path) -> pd.Series:
    """Read the ONI; each moving quarter goes to its central month.

    Args:
        raw: Raw data folder.

    Returns:
        Index by month.
    """
    table = pd.read_csv(raw / raw_files.ONI, sep=r"\s+")
    months = [
        pd.Period(year=int(y), month=_SEASONS.index(s) + 1, freq="M")
        for s, y in zip(table["SEAS"], table["YR"], strict=True)
    ]
    return pd.Series(table["ANOM"].to_numpy(), index=pd.PeriodIndex(months))


def read_harvest_calendar(raw: pathlib.Path) -> dict[str, pd.DataFrame]:
    """Read the monthly share of the harvest by department.

    Shares are averaged over the published years. The national row is the
    average, for departments without a calendar of their own.

    Args:
        raw: Raw data folder.

    Returns:
        For each crop, a table with departments as rows and months 0 to 11 as
        columns; rows add up to 1.
    """
    table = raw_table.read(raw / raw_files.HARVEST_CALENDAR)
    table[list(_MONTHS)] = (
        table[list(_MONTHS)].apply(pd.to_numeric, errors="coerce").fillna(0)
    )
    calendars = {}
    for name, crop in _CALENDAR_CROPS.items():
        own = table[table["cultivo"] == name]
        shares = own.groupby(
            own["c_digo_departamento"].str.zfill(units.DEPARTMENT_DIGITS)
        )[list(_MONTHS)].mean()
        shares.columns = pd.RangeIndex(units.MONTHS_PER_YEAR)
        shares = shares[shares.sum(axis=1) > 0]
        shares = shares.div(shares.sum(axis=1), axis=0)
        shares.loc[raw_files.NATIONAL_CALENDAR] = shares.mean()
        calendars[crop] = shares
    return calendars
