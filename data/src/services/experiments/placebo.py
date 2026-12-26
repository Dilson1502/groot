"""Placebo: the same model with the climate of shuffled years."""

import joblib
import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling.evaluation import metrics
from src.modeling.evaluation import schemes
from src.modeling.models import learners
from src.transforms.climate import shuffling
from src.transforms.features import modeling_table as blocks

_REPETITIONS = 30


def _future_years_r2(rows: pd.DataFrame, columns: tuple[str, ...]) -> float:
    """Evaluates LightGBM in future years.

    Args:
        rows: Rows of the modeling table.
        columns: Features.

    Returns:
        R² of all the test years together.
    """
    actual, predicted = [], []
    for train, test in schemes.FutureYears().generate_splits(rows):
        model = learners.Lgbm()
        model.fit(
            rows.iloc[train][list(columns)],
            rows["yield_t_ha"].to_numpy()[train],
        )
        predicted.append(model.predict(rows.iloc[test][list(columns)]))
        actual.append(rows["yield_t_ha"].to_numpy()[test])
    return metrics.r2(np.concatenate(actual), np.concatenate(predicted))


class Placebo:
    """Compares the real climate with the climate of shuffled years."""

    name = "placebo"
    tables = ("placebo",)

    def __init__(self, repetitions: int = _REPETITIONS) -> None:
        """Creates the experiment.

        Args:
            repetitions: Number of shuffles.
        """
        self._repetitions = repetitions

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluates the real climate and each shuffle.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        parts = []
        for crop, table in context.tables.items():
            columns = table.join_columns(
                blocks.HISTORY, blocks.CLIMATE, blocks.ENSO
            )
            versions = [table.rows] + [
                shuffling.shuffle_years(table, seed)
                for seed in range(self._repetitions)
            ]
            values = joblib.Parallel(n_jobs=settings.WORKERS)(
                joblib.delayed(_future_years_r2)(v, columns) for v in versions
            )
            seeds = pd.array([None, *range(self._repetitions)], dtype="Int64")
            parts.append(
                pd.DataFrame({"crop": crop, "seed": seeds, "r2": values})
            )
        return {"placebo": pd.concat(parts, ignore_index=True)}
