"""Climatology and standardized anomalies of the monthly cubes."""

import warnings

import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import climate


def climatology(cube: climate.MonthlyCube) -> tuple[np.ndarray, np.ndarray]:
    """Summarizes each calendar month over the baseline period.

    Args:
        cube: Monthly climate.

    Returns:
        Mean and standard deviation by municipality, variable and month.
    """
    start, end = (y - cube.first_year for y in settings.CLIMATE_BASELINE)
    baseline = cube.by_calendar_month()[:, :, start : end + 1, :]
    with warnings.catch_warnings():
        # San Andrés and Providencia have no soil moisture: they stay missing.
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(baseline, axis=2), np.nanstd(baseline, axis=2, ddof=1)


def anomalies(cube: climate.MonthlyCube) -> np.ndarray:
    """Standardizes by municipality, variable and calendar month.

    A variable without data (soil moisture in San Andres) becomes zero.

    Args:
        cube: Monthly climate.

    Returns:
        Anomalies with the shape of the cube values.
    """
    if cube.standardized:
        return cube.values
    mean, deviation = climatology(cube)
    deviation = np.where(deviation > 1e-6, deviation, np.nan)
    normal = (cube.by_calendar_month() - mean[:, :, None, :]) / deviation[
        :, :, None, :
    ]
    return np.nan_to_num(normal.reshape(cube.values.shape))


def oni_cube(
    oni: pd.Series, codes: tuple[str, ...], last_year: int
) -> climate.MonthlyCube:
    """Repeats the ONI for every municipality, like the climate cubes.

    Args:
        oni: Index by month.
        codes: Municipality codes.
        last_year: Last year to include.

    Returns:
        Cube already standardized.
    """
    months = pd.period_range(
        f"{settings.FIRST_CLIMATE_YEAR}-01", f"{last_year}-12", freq="M"
    )
    series = oni.reindex(months).ffill().to_numpy()
    return climate.MonthlyCube(
        codes,
        ("ONI",),
        settings.FIRST_CLIMATE_YEAR,
        np.broadcast_to(series, (len(codes), 1, len(months))),
        standardized=True,
    )
