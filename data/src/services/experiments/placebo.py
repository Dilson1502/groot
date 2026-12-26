"""Run a placebo: the same model with the climate of shuffled years."""

import numpy as np
import pandas as pd

from src.io.schemas import modeling
from src.modeling import parallel
from src.modeling import training
from src.modeling.evaluation import metrics
from src.modeling.evaluation import schemes
from src.modeling.models import learners
from src.transforms.climate import shuffling
from src.transforms.features import modeling_table as blocks

_REPETITIONS = 30


def _measure_future_r2(
    table: modeling.ModelingTable, seed: int | None
) -> float:
    """Evaluate LightGBM in future years.

    Args:
        table: Modeling table.
        seed: Seed that shuffles the years of the climate, or None for the real
            climate.

    Returns:
        R² of all the test years together.
    """
    rows = table.rows if seed is None else shuffling.shuffle_years(table, seed)
    features = rows[
        list(table.join_columns(blocks.HISTORY, blocks.CLIMATE, blocks.ENSO))
    ]
    y = rows["yield_t_ha"].to_numpy()
    actual, predicted = [], []
    for train, test in schemes.FutureYears().generate_splits(rows):
        predicted.append(
            training.fit_and_predict(
                learners.Lgbm,
                features.iloc[train],
                y[train],
                features.iloc[test],
            )
        )
        actual.append(y[test])
    return metrics.compute_r2(np.concatenate(actual), np.concatenate(predicted))


class Placebo:
    """Compare the real climate with the climate of shuffled years."""

    name = "placebo"
    tables = ("placebo",)

    def __init__(self, repetitions: int = _REPETITIONS) -> None:
        """Create the experiment.

        Args:
            repetitions: Number of shuffles.
        """
        self._repetitions = repetitions

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Evaluate the real climate and each shuffle.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        cases = [
            (crop, seed)
            for crop in context.tables
            for seed in (None, *range(self._repetitions))
        ]
        values = parallel.run_calls(
            _measure_future_r2,
            ((context.tables[crop], seed) for crop, seed in cases),
        )
        crops, seeds = zip(*cases, strict=True)
        output = pd.DataFrame({
            "crop": crops,
            "seed": pd.array(seeds, dtype="Int64"),
            "r2": values,
        })
        return {"placebo": output}
