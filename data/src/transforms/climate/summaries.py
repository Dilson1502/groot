"""Climate summaries of each municipality for the application."""

import numpy as np

from src.io.schemas import climate


def monthly_rainfall(chirps: climate.MonthlyCube) -> dict[str, list[int]]:
    """Averages the rainfall of each calendar month over the whole series.

    Args:
        chirps: Monthly rainfall.

    Returns:
        Twelve values in mm for each municipality with data.
    """
    by_month = np.nanmean(
        chirps.values.reshape(len(chirps.codes), -1, 12), axis=1
    )
    return {
        code: [round(v) for v in row]
        for code, row in zip(chirps.codes, by_month, strict=True)
        if np.isfinite(row).all()
    }


def temperature_trend(power: climate.MonthlyCube) -> dict[str, float]:
    """Fits a linear trend to the yearly mean temperature.

    Args:
        power: Monthly climate.

    Returns:
        Degrees Celsius per decade, by municipality.
    """
    j = power.variables.index("T2M")
    yearly = np.nanmean(
        power.values[:, j].reshape(len(power.codes), -1, 12), axis=2
    )
    slopes = np.polyfit(np.arange(yearly.shape[1]), yearly.T, 1)[0] * 10
    return {
        code: round(float(s), 3)
        for code, s in zip(power.codes, slopes, strict=True)
    }
