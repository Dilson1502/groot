"""Separate the national climate signal from the local one."""

from typing import Any

from linearmodels import panel as panel_models
import numpy as np
import pandas as pd

from src.config import settings
from src.io.schemas import modeling
from src.modeling import parallel
from src.modeling.models import panel
from src.services.experiments import model_specs
from src.transforms.climate import shuffling

MUNICIPALITY = "municipality"
MUNICIPALITY_AND_YEAR = "municipality + year"
_PERMUTATIONS = 300
_HIGH_QUANTILE = 0.95


def _estimate_coefficients(
    table: modeling.ModelingTable,
) -> list[dict[str, Any]]:
    """Estimate the effect in t/ha of one standard deviation of climate.

    Errors are clustered by municipality and year: the climate of a year is
    almost the same for many municipalities at once.

    Args:
        table: Modeling table.

    Returns:
        One row per type of effects and variable.
    """
    columns = list(model_specs.select_panel_columns(table))
    rows = table.rows.set_index(["code", "year"])
    output = []
    for name, with_year in (
        (MUNICIPALITY, False),
        (MUNICIPALITY_AND_YEAR, True),
    ):
        fitted = panel_models.PanelOLS(
            rows["yield_t_ha"],
            rows[columns],
            entity_effects=True,
            time_effects=with_year,
        ).fit(cov_type="clustered", cluster_entity=True, cluster_time=True)
        output += [
            {
                "crop": table.crop,
                "fixed_effects": name,
                "variable": v,
                "coefficient": fitted.params[v],
                "standard_error": fitted.std_errors[v],
                "p_value": fitted.pvalues[v],
            }
            for v in columns
        ]
    return output


def _measure_shuffled_r2(
    table: modeling.ModelingTable, seeds: np.ndarray
) -> list[list[float]]:
    """Measure what the climate of shuffled years explains.

    Args:
        table: Modeling table.
        seeds: Seeds of the shuffles.

    Returns:
        For each seed, the within R² with each type of effects.
    """
    columns = list(model_specs.select_panel_columns(table))
    y = table.rows["yield_t_ha"].to_numpy()
    output = []
    for seed in seeds:
        x = shuffling.shuffle_years(table, seed)[columns].to_numpy()
        output.append([
            panel.compute_within_r2(y, x, groups)
            for groups in _list_effects(table).values()
        ])
    return output


def _list_effects(table: modeling.ModelingTable) -> dict[str, list[np.ndarray]]:
    """List the types of effects to compare.

    Args:
        table: Modeling table.

    Returns:
        Groups of each row, once per fixed effect, by type.
    """
    code, year = (table.rows[c].to_numpy() for c in ("code", "year"))
    return {MUNICIPALITY: [code], MUNICIPALITY_AND_YEAR: [code, year]}


class NationalVersusLocal:
    """Compare municipality effects with municipality + year effects.

    With a year effect, only what climate explains between municipalities within
    the same year remains. Since the in-sample R² is never below zero, it is
    compared with the one given by the climate of shuffled years.
    """

    name = "fixed-effects panel"
    tables = ("panel_fixed_effects", "panel_coefficients")

    def __init__(self, permutations: int = _PERMUTATIONS) -> None:
        """Create the experiment.

        Args:
            permutations: Number of shuffles.
        """
        self._permutations = permutations

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Compare both types of effects in each crop.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        comparison, coefficients = [], []
        for table in context.tables.values():
            comparison += self._compare(table)
            coefficients += _estimate_coefficients(table)
        return {
            "panel_fixed_effects": pd.DataFrame(comparison),
            "panel_coefficients": pd.DataFrame(coefficients),
        }

    def _compare(self, table: modeling.ModelingTable) -> list[dict[str, Any]]:
        """Compare the real climate with the shuffled one.

        Args:
            table: Modeling table.

        Returns:
            One row per type of effects.
        """
        columns = list(model_specs.select_panel_columns(table))
        y = table.rows["yield_t_ha"].to_numpy()
        parts = np.array_split(np.arange(self._permutations), settings.WORKERS)
        shuffled = np.concatenate(
            parallel.run_calls(
                _measure_shuffled_r2, ((table, part) for part in parts)
            )
        )
        output = []
        for (name, groups), chance in zip(
            _list_effects(table).items(), shuffled.T, strict=True
        ):
            actual = panel.compute_within_r2(
                y, table.rows[columns].to_numpy(), groups
            )
            output.append({
                "crop": table.crop,
                "fixed_effects": name,
                "n": len(y),
                "within_r2": actual,
                "shuffled_r2_median": np.median(chance),
                "shuffled_r2_p95": np.quantile(chance, _HIGH_QUANTILE),
                "p_value": (1 + np.sum(chance >= actual)) / (1 + len(chance)),
            })
        return output
