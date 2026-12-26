"""Summarize the climate of each municipality for the application."""

import numpy as np

from src.config import units
from src.io.schemas import climate

_DECIMALS = 3


def average_monthly_rainfall(
    chirps: climate.MonthlyCube,
) -> dict[str, list[int]]:
    """Average the rainfall of each calendar month over the whole series.

    Args:
        chirps: Monthly rainfall.

    Returns:
        Twelve values in mm for each municipality with data.
    """
    by_month = np.nanmean(
        chirps.values.reshape(len(chirps.codes), -1, units.MONTHS_PER_YEAR),
        axis=1,
    )
    return {
        code: [round(v) for v in row]
        for code, row in zip(chirps.codes, by_month, strict=True)
        if np.isfinite(row).all()
    }


def fit_temperature_trend(power: climate.MonthlyCube) -> dict[str, float]:
    """Fit a linear trend to the yearly mean temperature.

    Args:
        power: Monthly climate.

    Returns:
        Degrees Celsius per decade, by municipality.
    """
    j = power.variables.index("T2M")
    yearly = np.nanmean(
        power.values[:, j].reshape(len(power.codes), -1, units.MONTHS_PER_YEAR),
        axis=2,
    )
    per_year = np.polyfit(np.arange(yearly.shape[1]), yearly.T, 1)[0]
    slopes = per_year * units.YEARS_PER_DECADE
    return {
        code: round(float(s), _DECIMALS)
        for code, s in zip(power.codes, slopes, strict=True)
    }
