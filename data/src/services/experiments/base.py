"""Define the interface of the experiments and the comparisons they share."""

from typing import Protocol

import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling.evaluation import metrics

ALL = "all"
WITHOUT_ADJUSTED_YEARS = "without uniform-adjustment years"
RETRAINED = "(retrained)"


class Experiment(Protocol):
    """Produce result tables, keyed by table name."""

    @property
    def name(self) -> str:
        """Give the name shown in the log."""

    @property
    def tables(self) -> tuple[str, ...]:
        """Name the tables that it returns."""

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Run the whole experiment.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """


def build_contribution_row(
    wide: pd.DataFrame, without: str, with_block: str
) -> dict[str, float]:
    """Measure what one model adds to another, as table columns.

    Args:
        wide: Result of `evaluator.by_model`.
        without: Model without the block.
        with_block: Model with the block.

    Returns:
        Columns with both R², their difference and its interval.
    """
    change = metrics.measure_contribution(
        wide["actual"].to_numpy(),
        wide[without].to_numpy(),
        wide[with_block].to_numpy(),
        wide.index.get_level_values("year").to_numpy(),
        wide.index.get_level_values("code").to_numpy(),
    )
    return {
        "n": len(wide),
        "r2_without": change.r2_without,
        "r2_with": change.r2_with,
        "delta_r2": change.delta,
        "ci_low": change.ci_low,
        "ci_high": change.ci_high,
    }


def split_by_years(
    wide: pd.DataFrame, adjusted_years: tuple[int, ...]
) -> dict[str, pd.DataFrame]:
    """Cut the same predictions by groups of years.

    Args:
        wide: Result of `evaluator.by_model`.
        adjusted_years: Years with a uniform adjustment.

    Returns:
        Rows of each group, by name.
    """
    year = wide.index.get_level_values("year")
    last_old = settings.LAST_YEAR_OLD_SERIES
    subsets = {
        ALL: wide,
        f"without {last_old + 1}": wide[year != last_old + 1],
        f"{year.min()}-{last_old}": wide[year <= last_old],
        f"{last_old + 1}-{year.max()}": wide[year > last_old],
    }
    if adjusted_years:
        subsets[WITHOUT_ADJUSTED_YEARS] = wide[~year.isin(adjusted_years)]
    return subsets
