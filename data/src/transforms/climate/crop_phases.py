"""Aggregates monthly climate by crop phase, following the harvest calendar."""

import numpy as np
import pandas as pd

from src.config import settings
from src.io import raw_files
from src.io.schemas import climate
from src.transforms.climate import anomalies

# Months before the harvest covered by each phase (both ends included).
PHASES = {
    settings.COFFEE: {
        "flowering": (8, 10),
        "filling": (2, 7),
        "harvest": (0, 1),
    },
    settings.COCOA: {"flowering": (5, 7), "filling": (1, 4), "harvest": (0, 0)},
}


def phase_weights(harvest: np.ndarray, window: tuple[int, int]) -> np.ndarray:
    """Weight of each month in a phase, for harvests spread over the year.

    Args:
        harvest: Share harvested in each of the 12 months.
        window: Months before the harvest, both ends included.

    Returns:
        24 weights that add up to 1: from January of the previous year to
        December.
    """
    weights = np.zeros(24)
    first, last = window
    for month, share in enumerate(harvest):
        for before in range(first, last + 1):
            weights[12 + month - before] += share / (last - first + 1)
    return weights


def by_phase(
    cube: climate.MonthlyCube,
    crop: str,
    harvest_calendar: pd.DataFrame,
    years: range,
) -> pd.DataFrame:
    """Aggregates monthly anomalies by phase, municipality and year.

    Args:
        cube: Monthly climate.
        crop: Crop.
        harvest_calendar: Monthly share of the harvest by department.
        years: Harvest years.

    Returns:
        Table indexed by code and year, with one `<variable>_<phase>` column
        each.
    """
    values = anomalies.anomalies(cube)
    departments = [
        c[:2]
        if c[:2] in harvest_calendar.index
        else raw_files.NATIONAL_CALENDAR
        for c in cube.codes
    ]
    columns = {}
    for phase, window in PHASES[crop].items():
        by_department = {
            d: phase_weights(harvest_calendar.loc[d].to_numpy(), window)
            for d in set(departments)
        }
        weights = np.stack([by_department[d] for d in departments])
        yearly = []
        for year in years:
            start = (year - 1 - cube.first_year) * 12
            yearly.append(
                np.einsum(
                    "mvt,mt->mv", values[:, :, start : start + 24], weights
                )
            )
        block = np.stack(yearly, axis=1)
        for j, variable in enumerate(cube.variables):
            columns[f"{variable}_{phase}"] = block[:, :, j].ravel()
    index = pd.MultiIndex.from_product(
        [cube.codes, years], names=["code", "year"]
    )
    return pd.DataFrame(columns, index=index)
