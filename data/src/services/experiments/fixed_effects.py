"""Separates the national climate signal from the local one."""

from typing import Any

from linearmodels import panel as panel_models
import numpy as np
import pandas as pd

from src.io.schemas import modeling
from src.modeling.models import panel
from src.services.experiments import model_specs
from src.transforms.climate import shuffling

MUNICIPALITY = "municipality"
MUNICIPALITY_AND_YEAR = "municipality + year"
_PERMUTATIONS = 300


def _coefficients(table: modeling.ModelingTable) -> list[dict[str, Any]]:
    """Effect in t/ha of one standard deviation of climate.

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


class NationalVersusLocal:
    """Compares municipality effects with municipality + year effects.

    With a year effect, only what climate explains between municipalities within
    the same year remains. Since the in-sample R² is never below zero, it is
    compared with the one given by the climate of shuffled years.
    """

    name = "fixed-effects panel"
    tables = ("panel_fixed_effects", "panel_coefficients")

    def __init__(self, permutations: int = _PERMUTATIONS) -> None:
        """Creates the experiment.

        Args:
            permutations: Number of shuffles.
        """
        self._permutations = permutations

    def run(
        self, context: modeling.ExperimentContext
    ) -> dict[str, pd.DataFrame]:
        """Compares both types of effects in each crop.

        Args:
            context: Prepared data.

        Returns:
            Result tables, by name.
        """
        comparison, coefficients = [], []
        for table in context.tables.values():
            comparison += self._compare(table)
            coefficients += _coefficients(table)
        return {
            "panel_fixed_effects": pd.DataFrame(comparison),
            "panel_coefficients": pd.DataFrame(coefficients),
        }

    def _compare(self, table: modeling.ModelingTable) -> list[dict[str, Any]]:
        """Compares the real climate with the shuffled one.

        Args:
            table: Modeling table.

        Returns:
            One row per type of effects.
        """
        columns = list(model_specs.select_panel_columns(table))
        y = table.rows["yield_t_ha"].to_numpy()
        code, year = (
            table.rows["code"].to_numpy(),
            table.rows["year"].to_numpy(),
        )
        effects = {MUNICIPALITY: [code], MUNICIPALITY_AND_YEAR: [code, year]}
        shuffled = [
            shuffling.shuffle_years(table, seed)[columns].to_numpy()
            for seed in range(self._permutations)
        ]
        output = []
        for name, groups in effects.items():
            actual = panel.compute_within_r2(
                y, table.rows[columns].to_numpy(), groups
            )
            chance = np.array([
                panel.compute_within_r2(y, x, groups) for x in shuffled
            ])
            output.append({
                "crop": table.crop,
                "fixed_effects": name,
                "n": len(y),
                "within_r2": actual,
                "shuffled_r2_median": np.median(chance),
                "shuffled_r2_p95": np.quantile(chance, 0.95),
                "p_value": (1 + np.sum(chance >= actual)) / (1 + len(chance)),
            })
        return output
