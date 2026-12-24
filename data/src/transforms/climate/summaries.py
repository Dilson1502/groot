"""Climate summaries of each municipality for the application."""

import numpy as np

from src.io.schemas import climate


def monthly_rainfall(chirps: climate.MonthlyCube) -> dict[str, list[int]]:
    """Mean rainfall of each month in mm, over the whole available series."""
    by_month = np.nanmean(chirps.values.reshape(len(chirps.codes), -1, 12), axis=1)
    return {
        code: [round(v) for v in row]
        for code, row in zip(chirps.codes, by_month) if np.isfinite(row).all()}


def temperature_trend(power: climate.MonthlyCube) -> dict[str, float]:
    """Linear trend of the yearly mean temperature, in °C per decade."""
    j = power.variables.index("T2M")
    yearly = np.nanmean(power.values[:, j].reshape(len(power.codes), -1, 12), axis=2)
    slopes = np.polyfit(np.arange(yearly.shape[1]), yearly.T, 1)[0] * 10
    return {code: round(float(s), 3) for code, s in zip(power.codes, slopes)}
