"""Decide which of two municipalities would yield more.

The rules were set before counting any pair; see DECISIONS.md.
"""

from typing import Any

import pandas as pd

from src.modeling.evaluation import pairs

# Leave the copied and the adjusted figures out of the main count.
OWN_FIGURES = "own figures"
ALL_FIGURES = "all"

CLEAR = "clear"
SLIGHT = "slight"
TIED = "tied"
MIN_CLEAR_PCT = 70
MIN_SLIGHT_PCT = 60

# Expect this score from choosing at random.
_GUESSING = 50


def test(
    rows: pd.DataFrame, key: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compare the municipalities of each past year.

    Args:
        rows: Columns of `pairs.compare`, and whether the yield is an own figure
            of its year in `is_own`.
        key: Columns that identify the forecast.

    Returns:
        One row per count, and one per count and group of differences.
    """
    counts = {
        OWN_FIGURES: pairs.compare(rows[rows["is_own"]]),
        ALL_FIGURES: pairs.compare(rows),
    }
    supported = decide_support(counts)
    validation = [
        {
            **key,
            "figures": name,
            "tested_years": int(rows["year"].nunique()),
            "n_pairs": count.n_pairs,
            **count.score.name_columns("score"),
            "last_yield_score": count.last_yield,
            **count.change.name_columns("change"),
            **count.floor.name_columns("floor"),
            **count.ceiling.name_columns("ceiling"),
            **supported,
        }
        for name, count in counts.items()
    ]
    odds = [
        {
            **key,
            "figures": name,
            "min_gap_pct": group.min_gap_pct,
            "n_pairs": group.n_pairs,
            "win_pct": group.win_pct,
            "tie_pct": group.tie_pct,
            **group.score.name_columns("score"),
            "verdict": decide_verdict(group),
        }
        for name, count in counts.items()
        for group in count.groups
    ]
    return validation, odds


def decide_support(counts: dict[str, pairs.PairTest]) -> dict[str, bool]:
    """Decide what can be said about two municipalities.

    Args:
        counts: Result of the main count and of the one with every figure.

    Returns:
        Whether a favorite, the one with less risk and the one with more
        potential can be named.
    """
    both = counts.values()
    simple_is_better = counts[OWN_FIGURES].change.ci_high < 0
    return {
        "favorite_supported": not simple_is_better
        and all(count.score.ci_low > _GUESSING for count in both),
        "floor_supported": all(count.floor.ci_low > 0 for count in both),
        "ceiling_supported": all(count.ceiling.ci_low > 0 for count in both),
    }


def decide_verdict(group: pairs.GapGroup) -> str:
    """Decide how sure the favorite of a group of pairs is.

    Args:
        group: Pairs with a similar difference.

    Returns:
        `CLEAR`, `SLIGHT` or `TIED`.
    """
    if not group.score.ci_low > _GUESSING:
        return TIED
    if group.win_pct >= MIN_CLEAR_PCT:
        return CLEAR
    return SLIGHT if group.win_pct >= MIN_SLIGHT_PCT else TIED
