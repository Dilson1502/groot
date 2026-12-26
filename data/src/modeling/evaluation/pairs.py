"""Test whether a forecast tells which of two municipalities yields more.

The favorite of a pair is the municipality with the higher central value. The
criterion was set before counting any pair; see DECISIONS.md.
"""

import dataclasses

import numpy as np
import pandas as pd

from src.config import settings
from src.config import units

# Group the differences between the central values by these lower ends, as a
# percentage of their mean.
GAPS_PCT = (0, 5, 10, 20, 40)

# Round to the decimals that the yields are published with.
_DECIMALS = 2
# Give these points to a favorite; a loss gives none.
_WIN = 100
_TIE = 50
_REPETITIONS = 2000
_INTERVAL = (0.025, 0.975)
_GROUPS = len(GAPS_PCT)
# Count what is tested besides the groups: the last yield and both limits.
_OTHER_TESTS = 3


@dataclasses.dataclass(frozen=True)
class Share:
    """Hold a percentage of the pairs, or a difference of two, and its interval.

    Attributes:
        value: Value with every pair.
        ci_low: Lower end of the 95% interval.
        ci_high: Upper end of the 95% interval.
    """

    value: float
    ci_low: float
    ci_high: float

    def name_columns(self, name: str) -> dict[str, float]:
        """Name the values as columns of a table.

        Args:
            name: Name of the percentage.

        Returns:
            The three values, by column.
        """
        return {
            name: self.value,
            f"{name}_ci_low": self.ci_low,
            f"{name}_ci_high": self.ci_high,
        }


@dataclasses.dataclass(frozen=True)
class GapGroup:
    """Count the pairs whose central values differ by a similar percentage.

    Attributes:
        min_gap_pct: Lower end of the difference.
        n_pairs: Number of pairs.
        win_pct: Percentage of pairs in which the favorite yielded more.
        tie_pct: Percentage of pairs with the same yield.
        score: Points of the favorite: 100 per win and 50 per tie.
    """

    min_gap_pct: int
    n_pairs: int
    win_pct: float
    tie_pct: float
    score: Share


@dataclasses.dataclass(frozen=True)
class PairTest:
    """Hold the result of comparing every two municipalities of a year.

    Attributes:
        n_pairs: Number of pairs.
        score: Points of the favorite: 100 per win and 50 per tie.
        last_yield: Points of the one with the higher last known yield.
        change: Points that the forecast adds to choosing by the last yield.
        floor: How much more often the municipality with the lower lower limit
            ended below the higher one, in percentage points.
        ceiling: How much more often the municipality with the higher upper
            limit ended above the lower one, in percentage points.
        groups: Results by difference between the central values.
    """

    n_pairs: int
    score: Share
    last_yield: float
    change: Share
    floor: Share
    ceiling: Share
    groups: tuple[GapGroup, ...]


def _score_choices(first: np.ndarray, actual: np.ndarray) -> np.ndarray:
    """Give points for choosing, in each pair, the one with the higher value.

    Args:
        first: Value to choose by, of each municipality.
        actual: Observed yield.

    Returns:
        Matrix with 100 for a win, 0 for a loss and 50 without a choice or
        with the same yield.
    """
    chosen = np.sign(first[:, None] - first[None, :])
    return _TIE * (1 + chosen * np.sign(actual[:, None] - actual[None, :]))


def _compare_limits(limit: np.ndarray, actual: np.ndarray) -> np.ndarray:
    """Compare who ended below the higher of two lower limits.

    Args:
        limit: Lower limit of each municipality.
        actual: Observed yield.

    Returns:
        Matrix with 100 when only the one with the lower limit ended below the
        threshold, -100 when only the other did, and 0 otherwise.
    """
    threshold = np.maximum(limit[:, None], limit[None, :])
    is_below = (actual[:, None] < threshold).astype(float)
    has_higher = np.sign(limit[:, None] - limit[None, :])
    return units.PERCENT * has_higher * (is_below.T - is_below)


def _find_gap_group(center: np.ndarray) -> np.ndarray:
    """Find the group of each pair by the difference of its central values.

    Args:
        center: Central value of each municipality.

    Returns:
        Matrix with positions of `GAPS_PCT`.
    """
    total = center[:, None] + center[None, :]
    gap = 2 * units.PERCENT * np.abs(center[:, None] - center[None, :])
    gap = np.divide(gap, total, out=np.zeros_like(total), where=total > 0)
    return np.searchsorted(GAPS_PCT, gap, side="right") - 1


def _evaluate_year(rows: pd.DataFrame) -> np.ndarray:
    """Evaluate every pair of a year.

    Args:
        rows: Rows of `compare` of one year.

    Returns:
        One matrix per statistic, with each pair once: the pairs and the points
        of each group; the points by the last yield, the lower limits and the
        upper limits; and the wins and the ties of each group.
    """
    actual = rows["actual"].to_numpy().round(_DECIMALS)
    last = rows["last"].to_numpy().round(_DECIMALS)
    center = rows["center"].to_numpy()
    points = _score_choices(center, actual)
    group = _find_gap_group(center)
    inside = [group == i for i in range(_GROUPS)]
    is_tie = actual[:, None] == actual[None, :]
    matrices = np.stack([
        *inside,
        *(points * mask for mask in inside),
        _score_choices(last, actual),
        _compare_limits(rows["low"].to_numpy(), actual),
        # Change the signs, which turns the upper limits into lower ones.
        _compare_limits(-rows["high"].to_numpy(), -actual),
        *((points == _WIN) & mask for mask in inside),
        *(is_tie & mask for mask in inside),
    ]).astype(float)
    return np.triu(matrices, k=1)


def _divide(total: np.ndarray, count: np.ndarray) -> np.ndarray:
    """Divide, leaving out what has no pairs.

    Args:
        total: Sums.
        count: Number of pairs of each sum.

    Returns:
        The means, missing where there are no pairs.
    """
    return np.divide(
        total, count, out=np.full(total.shape, np.nan), where=count > 0
    )


def _share(value: float, draws: np.ndarray) -> Share:
    """Add the interval to a value.

    Args:
        value: Value with every pair.
        draws: Value in each bootstrap draw.

    Returns:
        The value with its interval, which is missing without pairs.
    """
    known = draws[np.isfinite(draws)]
    if not len(known):
        return Share(float(value), np.nan, np.nan)
    low, high = np.quantile(known, _INTERVAL)
    return Share(float(value), float(low), float(high))


def compare(rows: pd.DataFrame, repetitions: int = _REPETITIONS) -> PairTest:
    """Compare every two municipalities of the same year.

    The bootstrap resamples years and municipalities at once, because the pairs
    share both.

    Args:
        rows: Code, year, actual yield, last yield known when the forecast was
            made, and its lower limit, central value and upper limit, in the
            columns `code`, `year`, `actual`, `last`, `low`, `center` and
            `high`.
        repetitions: Number of bootstrap draws.

    Returns:
        Points of the forecast and of the simple rule.
    """
    code_pos, codes = pd.factorize(rows["code"])
    years = np.unique(rows["year"])
    rng = np.random.default_rng(settings.SEED)
    year_draws, code_draws = (
        rng.multinomial(n, np.full(n, 1 / n), size=repetitions).astype(float)
        for n in (len(years), len(codes))
    )
    # Use single precision, which is twice as fast. It is exact here because
    # every sum of a row is a whole number below 2 ** 24.
    single_draws = code_draws.astype(np.float32)
    resampled = 2 * _GROUPS + _OTHER_TESTS
    draws = np.zeros((resampled, repetitions))
    total = np.zeros(resampled + 2 * _GROUPS)
    for position, year in enumerate(years):
        is_year = (rows["year"] == year).to_numpy()
        matrices = _evaluate_year(rows[is_year])
        total += matrices.sum(axis=(1, 2))
        weights = code_draws[:, code_pos[is_year]]
        single = single_draws[:, code_pos[is_year]]
        for i, matrix in enumerate(matrices[:resampled]):
            rows_sum = single @ matrix.astype(np.float32)
            sums = np.sum(rows_sum * weights, axis=1)
            draws[i] += year_draws[:, position] * sums
    return _summarize(total, draws)


def _summarize(total: np.ndarray, draws: np.ndarray) -> PairTest:
    """Turn the sums over the pairs into percentages.

    Args:
        total: Sum of each matrix of `_evaluate_year`.
        draws: Sum of the first ones in each bootstrap draw.

    Returns:
        The result of the test.
    """
    count, points = total[:_GROUPS], total[_GROUPS : 2 * _GROUPS]
    drawn_count, drawn_points = draws[:_GROUPS], draws[_GROUPS : 2 * _GROUPS]
    last, floor, ceiling = (2 * _GROUPS + i for i in range(_OTHER_TESTS))
    wins, ties = np.split(total[2 * _GROUPS + _OTHER_TESTS :], 2)
    n_pairs, drawn_pairs = count.sum(), drawn_count.sum(axis=0)
    score = _divide(points.sum(keepdims=True), n_pairs[None])[0]
    drawn_score = _divide(drawn_points.sum(axis=0), drawn_pairs)
    means = _divide(total[: ceiling + 1], np.full(ceiling + 1, n_pairs))
    drawn = _divide(
        draws[: ceiling + 1], np.tile(drawn_pairs, (ceiling + 1, 1))
    )
    scores = _divide(points, count)
    drawn_scores = _divide(drawn_points, drawn_count)
    win_pct, tie_pct = (
        units.PERCENT * _divide(part, count) for part in (wins, ties)
    )
    return PairTest(
        n_pairs=int(n_pairs),
        score=_share(score, drawn_score),
        last_yield=float(means[last]),
        change=_share(score - means[last], drawn_score - drawn[last]),
        floor=_share(means[floor], drawn[floor]),
        ceiling=_share(means[ceiling], drawn[ceiling]),
        groups=tuple(
            GapGroup(
                min_gap_pct=gap,
                n_pairs=int(count[i]),
                win_pct=float(win_pct[i]),
                tie_pct=float(tie_pct[i]),
                score=_share(scores[i], drawn_scores[i]),
            )
            for i, gap in enumerate(GAPS_PCT)
        ),
    )
