"""Compute error metrics and bootstrap intervals."""

import functools

import numpy as np
import pandas as pd
from scipy import stats

from src.config import settings
from src.config import units
from src.io.schemas import modeling

_REPETITIONS = 2000
_INTERVAL = (0.025, 0.975)
_TERCILES = 3


def compute_r2(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Compute R² against the mean of the evaluated rows.

    Args:
        actual: Observed values.
        predicted: Predicted values.

    Returns:
        R², which is 1 when perfect.
    """
    return 1 - np.sum((actual - predicted) ** 2) / np.sum(
        (actual - np.mean(actual)) ** 2
    )


def summarize_errors(
    actual: np.ndarray, predicted: np.ndarray
) -> dict[str, float]:
    """Compute the error metrics of a prediction.

    Args:
        actual: Observed values.
        predicted: Predicted values.

    Returns:
        Number of rows, R², RMSE and MAE.
    """
    error = actual - predicted
    return {
        "n": len(actual),
        "r2": compute_r2(actual, predicted),
        "rmse": float(np.sqrt(np.mean(error**2))),
        "mae": float(np.mean(np.abs(error))),
    }


def _sum_by_cell(
    values: np.ndarray,
    year_pos: np.ndarray,
    code_pos: np.ndarray,
    shape: tuple[int, int],
) -> np.ndarray:
    """Add up the values of each combination of year and municipality.

    Args:
        values: One value per row.
        year_pos: Position of the year of each row.
        code_pos: Position of the municipality of each row.
        shape: Number of years and of municipalities.

    Returns:
        Matrix with years as rows and municipalities as columns.
    """
    flat = np.bincount(
        year_pos * shape[1] + code_pos, values, minlength=shape[0] * shape[1]
    )
    return flat.reshape(shape)


@functools.lru_cache(maxsize=8)
def _draw_weights(
    years: int, codes: int, repetitions: int
) -> tuple[np.ndarray, ...]:
    """Draw how many times each year and municipality is repeated.

    The draws only depend on the numbers, which are the same in most
    comparisons, so they are kept.

    Args:
        years: Number of years.
        codes: Number of municipalities.
        repetitions: Number of bootstrap draws.

    Returns:
        One matrix for the years and another for the municipalities, with one
        row per draw. They cannot be modified.
    """
    rng = np.random.default_rng(settings.SEED)
    draws = tuple(
        rng.multinomial(n, np.full(n, 1 / n), size=repetitions).astype(float)
        for n in (years, codes)
    )
    for matrix in draws:
        matrix.setflags(write=False)
    return draws


def measure_contribution(
    actual: np.ndarray,
    without: np.ndarray,
    with_block: np.ndarray,
    years: np.ndarray,
    codes: np.ndarray,
    repetitions: int = _REPETITIONS,
) -> modeling.Contribution:
    """Compare two predictions of the same rows.

    The bootstrap resamples years and municipalities at once: errors within a
    year, or within a municipality, are not independent, and treating them as
    such would give intervals that are too narrow. The sums by year and
    municipality are computed only once, and each repetition just weights them.

    Args:
        actual: Observed yields.
        without: Prediction without the block.
        with_block: Prediction with the block.
        years: Year of each row.
        codes: Municipality of each row.
        repetitions: Number of bootstrap draws.

    Returns:
        R² of both predictions and the interval of their difference.
    """
    year_pos, unique_years = pd.factorize(years)
    code_pos, unique_codes = pd.factorize(codes)
    shape = (len(unique_years), len(unique_codes))
    year_draws, code_draws = _draw_weights(*shape, repetitions)

    def add_weighted(values: np.ndarray) -> np.ndarray:
        """Add up the values in each bootstrap draw.

        Args:
            values: One value per row.

        Returns:
            One sum per draw.
        """
        cells = _sum_by_cell(values, year_pos, code_pos, shape)
        return np.sum((year_draws @ cells) * code_draws, axis=1)

    weight, total = add_weighted(np.ones(len(actual))), add_weighted(actual)
    variation = add_weighted(actual**2) - total**2 / weight
    deltas = (
        add_weighted((actual - without) ** 2 - (actual - with_block) ** 2)
        / variation
    )
    low, high = np.quantile(deltas, _INTERVAL)
    return modeling.Contribution(
        compute_r2(actual, without),
        compute_r2(actual, with_block),
        float(low),
        float(high),
    )


def summarize_ranking(
    actual: np.ndarray,
    predicted: np.ndarray,
    department: np.ndarray,
    ranks: bool = True,
) -> dict[str, float]:
    """Measure whether a prediction gets the level and the order.

    The level is measured with R²; the order, with Spearman and terciles. The
    intervals resample whole departments, because nearby municipalities are
    alike. The Spearman ranks are computed only once, with every municipality.

    Args:
        actual: Observed relative yield.
        predicted: Predicted relative yield.
        department: Department of each municipality.
        ranks: False for a constant baseline, which does not order anything.

    Returns:
        Metrics by name; without `ranks`, only the ones about the level.
    """
    actual_rank, predicted_rank = (
        stats.rankdata(actual),
        stats.rankdata(predicted),
    )
    groups, names = pd.factorize(department)

    def add_by_department(values: np.ndarray) -> np.ndarray:
        """Add up the values of each department.

        Args:
            values: One value per municipality.

        Returns:
            One sum per department.
        """
        return np.bincount(groups, values, minlength=len(names))

    count = len(names)
    draws = np.random.default_rng(settings.SEED).multinomial(
        count, np.full(count, 1 / count), size=_REPETITIONS
    )
    n = draws @ add_by_department(np.ones(len(actual)))

    def compute_covariance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """Compute, in each draw, the sum of products around the means.

        Args:
            a: One value per municipality.
            b: One value per municipality.

        Returns:
            One value per draw.
        """
        return (
            draws @ add_by_department(a * b)
            - (draws @ add_by_department(a))
            * (draws @ add_by_department(b))
            / n
        )

    r2_draws = 1 - (
        draws @ add_by_department((actual - predicted) ** 2)
    ) / compute_covariance(actual, actual)
    result = {"n": len(actual), "r2": compute_r2(actual, predicted)}
    result["r2_ci_low"], result["r2_ci_high"] = np.quantile(r2_draws, _INTERVAL)
    if not ranks:
        return result
    rho = compute_covariance(actual_rank, predicted_rank) / np.sqrt(
        compute_covariance(actual_rank, actual_rank)
        * compute_covariance(predicted_rank, predicted_rank)
    )
    result["spearman"] = np.corrcoef(actual_rank, predicted_rank)[0, 1]
    result["spearman_ci_low"], result["spearman_ci_high"] = np.quantile(
        rho, _INTERVAL
    )
    low = predicted_rank <= len(actual) / _TERCILES
    high_cut = 2 * len(actual) / _TERCILES
    high = predicted_rank > high_cut
    result["low_tercile"], result["high_tercile"] = (
        actual[low].mean(),
        actual[high].mean(),
    )
    # Compare it with a third, which is what chance would give.
    result["pct_high_correct"] = (
        units.PERCENT * (actual_rank > high_cut)[high].mean()
    )
    return result
