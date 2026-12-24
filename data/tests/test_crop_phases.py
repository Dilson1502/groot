"""Tests of the climate aggregation by crop phase."""

import numpy as np
import pandas as pd
import pytest

from src.config import settings
from src.io import raw_files
from src.io.schemas import climate
from src.transforms.climate import anomalies
from src.transforms.climate import crop_phases

_MONTHS = (2025 - settings.FIRST_CLIMATE_YEAR + 1) * 12


def _cube(
    values: np.ndarray, standardized: bool = False
) -> climate.MonthlyCube:
    return climate.MonthlyCube(
        ("05001",),
        ("X",),
        settings.FIRST_CLIMATE_YEAR,
        values[None, None],
        standardized,
    )


@pytest.mark.parametrize("window", [(8, 10), (2, 7), (0, 1), (0, 0)])
def test_phase_weights_add_up_to_one(window: tuple[int, int]) -> None:
    assert crop_phases.phase_weights(
        np.full(12, 1 / 12), window
    ).sum() == pytest.approx(1)


def test_phase_weights_find_the_previous_months() -> None:
    harvest = np.zeros(12)
    harvest[0] = 1  # The whole harvest in January.
    weights = crop_phases.phase_weights(harvest, (0, 1))
    assert list(np.flatnonzero(weights)) == [
        11,
        12,
    ]  # Previous December and January.


def test_anomalies_use_only_the_baseline_period() -> None:
    values = np.random.default_rng(0).normal(20, 1, _MONTHS)
    baseline = (
        settings.CLIMATE_BASELINE[1] - settings.CLIMATE_BASELINE[0] + 1
    ) * 12
    before = anomalies.anomalies(_cube(values))[0, 0, :baseline].copy()
    values[baseline:] += 5
    after = anomalies.anomalies(_cube(values))[0, 0]
    np.testing.assert_allclose(before, after[:baseline])
    assert after[baseline:].mean() > 3


def test_by_phase_takes_the_right_month() -> None:
    values = np.zeros(_MONTHS)
    values[(2010 - settings.FIRST_CLIMATE_YEAR) * 12] = 1  # January 2010.
    calendar = pd.DataFrame(
        [[1.0] + [0.0] * 11], index=[raw_files.NATIONAL_CALENDAR]
    )
    table = crop_phases.by_phase(
        _cube(values, standardized=True),
        settings.COCOA,
        calendar,
        range(2009, 2012),
    )
    assert table["X_harvest"].to_list() == [0, 1, 0]
