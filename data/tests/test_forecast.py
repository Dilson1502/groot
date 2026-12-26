"""Test the ranges of the forecast and the rule that was set first."""

import numpy as np
import pandas as pd
import pytest

from src.modeling.evaluation import ranges
from src.modeling.models import quantiles
from src.services.experiments import horizons
from src.services.publishing import forecast_rows

_CORRECTIONS = [ranges.add_errors, ranges.correct_conformally]


def _build_predicted(rows: int) -> np.ndarray:
    """Build the same quantiles, around 5 t/ha, for every row.

    Args:
        rows: Number of rows.

    Returns:
        One column per quantile.
    """
    return np.tile([4.9, 4.95, 5.0, 5.05, 5.1], (rows, 1))


@pytest.mark.parametrize("correct", _CORRECTIONS)
def test_a_range_only_uses_the_errors_of_earlier_years(
    correct: ranges.Correction,
) -> None:
    years = np.repeat(range(2013, 2020), 50)
    predicted = _build_predicted(len(years))
    actual = 5 + np.random.default_rng(1).normal(size=len(years))
    before = ranges.correct_by_year(actual, predicted, years, correct)
    actual[years >= 2017] += 3
    after = ranges.correct_by_year(actual, predicted, years, correct)
    np.testing.assert_array_equal(before[years <= 2017], after[years <= 2017])
    last = years == 2019
    assert (after[last, -1] > before[last, -1]).all()


def test_the_first_years_have_no_range() -> None:
    years = np.arange(2013, 2020)
    table = ranges.correct_by_year(
        np.ones(7), _build_predicted(7), years, ranges.keep_unchanged
    )
    known = np.isfinite(table).all(axis=1)
    assert years[known].tolist() == [2016, 2017, 2018, 2019]


def test_a_longer_forecast_waits_for_errors_that_were_already_known() -> None:
    years = np.repeat(range(2015, 2024), 50)
    predicted = _build_predicted(len(years))
    actual = 5 + np.random.default_rng(1).normal(size=len(years))
    before = ranges.correct_by_year(
        actual, predicted, years, ranges.correct_conformally, 3
    )
    known = np.isfinite(before).all(axis=1)
    assert np.unique(years[known]).tolist() == [2020, 2021, 2022, 2023]
    actual[years >= 2021] += 3
    after = ranges.correct_by_year(
        actual, predicted, years, ranges.correct_conformally, 3
    )
    np.testing.assert_array_equal(before[known], after[known])


@pytest.mark.parametrize("correct", _CORRECTIONS)
def test_corrected_ranges_contain_their_share(
    correct: ranges.Correction,
) -> None:
    actual = 5 + np.random.default_rng(2).normal(size=4000)
    limits = correct(_build_predicted(4000), actual, _build_predicted(4000))
    assert (np.diff(limits, axis=1) >= 0).all()
    wide = (actual >= limits[:, 0]) & (actual <= limits[:, -1])
    narrow = (actual >= limits[:, 1]) & (actual <= limits[:, -2])
    assert wide.mean() == pytest.approx(0.8, abs=0.01)
    assert narrow.mean() == pytest.approx(0.5, abs=0.01)


def test_the_quantile_models_order_their_limits_and_contain_most_yields() -> (
    None
):
    rng = np.random.default_rng(3)
    x = pd.DataFrame(rng.normal(size=(1500, 2)))
    y = x[0].to_numpy() + rng.normal(size=1500)
    model = quantiles.LgbmQuantiles()
    model.fit(x, y)
    limits = model.predict(x)
    assert (np.diff(limits, axis=1) >= 0).all()
    inside = (y >= limits[:, 0]) & (y <= limits[:, -1])
    assert 0.7 < inside.mean() < 0.95


def test_the_pinball_loss_prefers_the_true_quantiles() -> None:
    actual = np.random.default_rng(4).normal(size=5000)
    true = np.quantile(actual, quantiles.QUANTILES)
    good, shifted, wide = (
        ranges.compute_pinball_loss(actual, np.tile(q, (5000, 1)))
        for q in (true, true + 1, true * 3)
    )
    assert good < min(shifted, wide)


@pytest.mark.parametrize(
    ("coverage", "recent", "ci_low", "expected"),
    [
        (80, 76, 0.01, True),
        (74.9, 80, 0.01, False),
        (80, 74.9, 0.01, False),
        (80, 80, 0, False),
    ],
)
def test_the_first_rule_needs_every_condition(
    coverage: float, recent: float, ci_low: float, expected: bool
) -> None:
    validation = pd.DataFrame({
        "crop": "coffee",
        "subset": ["all", "2019-2020"],
        "coverage_pct": [coverage, recent],
        "ci_low": ci_low,
    })
    by_year = pd.DataFrame({
        "crop": "coffee",
        "year": [2018, 2019, 2020],
        "coverage_pct": [90, 60, 80],
    })
    test = forecast_rows.find_test(
        {"forecast_validation": validation, "forecast_by_year": by_year},
        "coffee",
    )
    assert test.meets_first_rule == expected
    assert test.worst["year"] == 2019


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, True),
        ({"tested_years": 3}, False),
        ({"coverage_pct": 74.9}, False),
        ({"pinball_last_yield": 0.1}, False),
        ({"pinball_national": 0.1}, False),
    ],
)
def test_the_rule_of_the_years_ahead_needs_every_condition(
    changes: dict[str, float], expected: bool
) -> None:
    row = {
        "tested_years": 4,
        "coverage_pct": 75,
        "pinball_loss": 0.1,
        "pinball_last_yield": 0.2,
        "pinball_national": 0.2,
    }
    assert horizons.meets_rule({**row, **changes}) == expected
