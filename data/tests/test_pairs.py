"""Test the comparison of municipalities and its rules."""

import numpy as np
import pandas as pd
import pytest

from src.modeling.evaluation import pairs
from src.services.experiments import comparisons
from src.transforms.eva import audit


def _build_rows(**columns: list[float]) -> pd.DataFrame:
    """Build the rows of one year, one per municipality.

    Args:
        **columns: Values that replace the default ones. `actual` is required.

    Returns:
        Rows for `pairs.compare`.
    """
    size = len(columns["actual"])
    return pd.DataFrame({
        "code": [f"{i:05}" for i in range(size)],
        "year": 2020,
        "last": 1.0,
        "low": 0.5,
        "center": 1.0,
        "high": 1.5,
        **columns,
    })


def _build_group(win_pct: float, ci_low: float) -> pairs.GapGroup:
    """Build a group of pairs.

    Args:
        win_pct: Percentage of pairs that the favorite won.
        ci_low: Lower end of the interval of its score.

    Returns:
        The group.
    """
    return pairs.GapGroup(0, 10, win_pct, 0, pairs.Share(win_pct, ci_low, 90))


def _build_test(score: float, change: float, limits: float) -> pairs.PairTest:
    """Build the result of a test from the ends that decide it.

    Args:
        score: Lower end of the score.
        change: Upper end of the change against the simple rule.
        limits: Lower end of the results of both limits.

    Returns:
        The result.
    """
    share = pairs.Share(limits + 1, limits, limits + 2)
    return pairs.PairTest(
        n_pairs=10,
        score=pairs.Share(score + 1, score, score + 2),
        last_yield=50,
        change=pairs.Share(change - 1, change - 2, change),
        floor=share,
        ceiling=share,
        groups=(),
    )


def test_counts_wins_ties_and_losses_by_difference() -> None:
    # Make the favorite lose both pairs with the first one. The other pair ties,
    # because only two decimals are published.
    rows = _build_rows(
        center=[1.0, 1.02, 2.0], actual=[1.2, 1.1, 1.104], last=[3, 2, 2]
    )
    result = pairs.compare(rows, repetitions=50)
    assert result.n_pairs == 3
    small, large = result.groups[0], result.groups[-1]
    assert (small.n_pairs, small.win_pct, small.tie_pct) == (1, 0, 0)
    assert (large.n_pairs, large.win_pct, large.tie_pct) == (2, 0, 50)
    assert large.score.value == 25
    assert result.score.value == pytest.approx(50 / 3)
    # Expect the last yield to be right twice and to choose nobody once.
    assert result.last_yield == pytest.approx(250 / 3)
    assert result.change.value == pytest.approx(-200 / 3)


def test_only_compares_municipalities_of_the_same_year() -> None:
    rows = _build_rows(actual=[1, 2, 3, 4]).assign(
        code=["a", "b", "a", "b"], year=[2019, 2019, 2020, 2020]
    )
    assert pairs.compare(rows, repetitions=10).n_pairs == 2


def test_the_limits_are_tested_against_the_same_threshold() -> None:
    # Set the threshold at 0.8: only the one with the lower limit ends below it.
    safe = pairs.compare(_build_rows(low=[0.8, 0.5], actual=[0.9, 0.7]), 10)
    assert safe.floor.value == 100
    both = pairs.compare(_build_rows(low=[0.8, 0.5], actual=[0.7, 0.6]), 10)
    assert both.floor.value == 0
    wrong = pairs.compare(_build_rows(low=[0.8, 0.5], actual=[0.7, 0.9]), 10)
    assert wrong.floor.value == -100
    high = pairs.compare(_build_rows(high=[1.5, 1.2], actual=[1.3, 1.1]), 10)
    assert high.ceiling.value == 100


def test_the_interval_tells_a_real_order_from_chance() -> None:
    rng = np.random.default_rng(1)
    codes, years = np.meshgrid(np.arange(60), np.arange(2013, 2021))
    level = 1 + codes.ravel() / 60
    actual = level + rng.normal(scale=0.3, size=level.size)
    rows = pd.DataFrame({
        "code": codes.ravel(),
        "year": years.ravel(),
        "actual": actual,
        "last": rng.permuted(level),
        "low": level - 0.4,
        "center": level,
        "high": level + 0.4,
    })
    good = pairs.compare(rows, 200)
    assert good.score.ci_low > 60
    assert good.change.ci_low > 0
    assert good.floor.ci_low > 0
    assert good.ceiling.ci_low > 0
    wins = [group.win_pct for group in good.groups]
    assert wins == sorted(wins)
    chance = pairs.compare(rows.assign(center=rng.permuted(level)), 200)
    assert chance.score.ci_low < 50 < chance.score.ci_high


@pytest.mark.parametrize(
    ("win_pct", "ci_low", "expected"),
    [
        (70, 51, "clear"),
        (69.9, 51, "slight"),
        (60, 51, "slight"),
        (59.9, 51, "tied"),
        (80, 50, "tied"),
        (np.nan, np.nan, "tied"),
    ],
)
def test_the_verdict_needs_wins_and_certainty(
    win_pct: float, ci_low: float, expected: str
) -> None:
    assert comparisons.decide_verdict(_build_group(win_pct, ci_low)) == expected


@pytest.mark.parametrize(
    ("own", "every", "expected"),
    [
        ((51, 1, 1), (51, 1, 1), [True, True, True]),
        ((50, 1, 1), (51, 1, 1), [False, True, True]),
        ((51, 1, 1), (50, 1, 0), [False, False, False]),
        # Make the simple rule provably better.
        ((51, -1, 1), (51, 1, 1), [False, True, True]),
    ],
)
def test_both_counts_must_support_what_is_said(
    own: tuple[float, float, float],
    every: tuple[float, float, float],
    expected: list[bool],
) -> None:
    counts = {"own figures": _build_test(*own), "all": _build_test(*every)}
    assert list(comparisons.decide_support(counts).values()) == expected


def test_copied_and_adjusted_figures_are_not_own() -> None:
    records = pd.DataFrame({
        "crop": "coffee",
        "code": ["a", "a", "b", "b", "c", "c"],
        "year": [2019, 2020] * 3,
        "yield_t_ha": [1, 1, 1, 1.1, 2, 2.2],
        "harvested_ha": 10,
        "production_t": 10,
    })
    assert audit.find_flags(records, (2020,)) == {
        ("a", 2020): "copied",
        ("b", 2020): "adjusted",
        ("c", 2020): "adjusted",
    }
    assert audit.find_flags(records, ()) == {("a", 2020): "copied"}
