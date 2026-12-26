"""Name the models that the experiments compare."""

from collections.abc import Callable

from src.io.schemas import modeling
from src.modeling.models import base
from src.modeling.models import baselines
from src.modeling.models import learners
from src.modeling.models import panel
from src.transforms.features import modeling_table as blocks

PREVIOUS_YEAR = "baseline: previous year"
PAST_MEAN = "baseline: historical mean"
TRAINING_MEAN = "baseline: training mean"
RIDGE_HISTORY = "ridge: history"
RIDGE_HISTORY_CLIMATE = "ridge: history+climate"
LGBM_HISTORY = "lgbm: history"
LGBM_HISTORY_CLIMATE = "lgbm: history+climate+ENSO"
LGBM_CLIMATE = "lgbm: climate only"
PANEL_CLIMATE = "FE panel + climate"
RIDGE_LOCATION = "ridge: location"
RIDGE_LOCATION_CLIMATE = "ridge: location+climate"
LGBM_LOCATION = "lgbm: location"
LGBM_LOCATION_CLIMATE = "lgbm: location+climate+ENSO"

# Use few variables in the panel: with fixed effects and few years, 21 would be
# redundant.
_PANEL_VARIABLES = ("PRECTOTCORR", "T2M", "ALLSKY_SFC_SW_DWN")


def select_panel_columns(table: modeling.ModelingTable) -> tuple[str, ...]:
    """Select rainfall, temperature and radiation in each phase.

    Args:
        table: Modeling table.

    Returns:
        Names of the columns.
    """
    return tuple(
        c
        for c in table.blocks[blocks.CLIMATE]
        if c.rsplit("_", 1)[0] in _PANEL_VARIABLES
    )


def list_baseline_specs() -> list[base.ModelSpec]:
    """List the baselines that use the history.

    Returns:
        Previous year and historical mean.
    """
    return [
        base.ModelSpec(
            PREVIOUS_YEAR, lambda: baselines.ColumnBaseline("lag1"), ("lag1",)
        ),
        base.ModelSpec(
            PAST_MEAN,
            lambda: baselines.ColumnBaseline("past_mean"),
            ("past_mean",),
        ),
    ]


def list_history_specs(
    table: modeling.ModelingTable,
    create_ridge: Callable[[], base.Model] = learners.Ridge,
    create_lgbm: Callable[[], base.Model] = learners.Lgbm,
) -> list[base.ModelSpec]:
    """List the models that measure what climate adds to the history.

    Args:
        table: Modeling table.
        create_ridge: Creates the ridge regression.
        create_lgbm: Creates the LightGBM model.

    Returns:
        Each model without and with climate.
    """
    history = table.join_columns(blocks.HISTORY)
    return [
        base.ModelSpec(RIDGE_HISTORY, create_ridge, history),
        base.ModelSpec(
            RIDGE_HISTORY_CLIMATE,
            create_ridge,
            table.join_columns(blocks.HISTORY, blocks.CLIMATE),
        ),
        base.ModelSpec(LGBM_HISTORY, create_lgbm, history),
        base.ModelSpec(
            LGBM_HISTORY_CLIMATE,
            create_lgbm,
            table.join_columns(blocks.HISTORY, blocks.CLIMATE, blocks.ENSO),
        ),
    ]


def build_climate_only_spec(table: modeling.ModelingTable) -> base.ModelSpec:
    """Describe the model without history.

    Args:
        table: Modeling table.

    Returns:
        LightGBM with climate, its long-term mean and ENSO.
    """
    return base.ModelSpec(
        LGBM_CLIMATE,
        learners.Lgbm,
        table.join_columns(blocks.CLIMATE, blocks.CLIMATOLOGY, blocks.ENSO),
    )


def build_panel_spec(table: modeling.ModelingTable) -> base.ModelSpec:
    """Describe the fixed effects panel.

    Args:
        table: Modeling table.

    Returns:
        The panel with its climate variables.
    """
    return base.ModelSpec(
        PANEL_CLIMATE,
        panel.FixedEffectsPanel,
        ("code", *select_panel_columns(table)),
    )


def list_no_history_specs(
    table: modeling.ModelingTable,
) -> list[base.ModelSpec]:
    """List the models for places without yield records of their own.

    Args:
        table: Modeling table.

    Returns:
        Each model without and with climate, and the baseline.
    """
    location = table.join_columns(blocks.LOCATION)
    return [
        base.ModelSpec(TRAINING_MEAN, baselines.TrainingMean, location),
        base.ModelSpec(RIDGE_LOCATION, learners.Ridge, location),
        base.ModelSpec(
            RIDGE_LOCATION_CLIMATE,
            learners.Ridge,
            table.join_columns(blocks.LOCATION, blocks.CLIMATE),
        ),
        base.ModelSpec(LGBM_LOCATION, learners.Lgbm, location),
        base.ModelSpec(
            LGBM_LOCATION_CLIMATE,
            learners.Lgbm,
            table.join_columns(blocks.LOCATION, blocks.CLIMATE, blocks.ENSO),
        ),
        build_climate_only_spec(table),
    ]
