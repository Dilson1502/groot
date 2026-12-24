"""Named models that the experiments compare."""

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

# The panel uses few variables: with fixed effects and few years, 21 would be
# redundant.
_PANEL_VARIABLES = ("PRECTOTCORR", "T2M", "ALLSKY_SFC_SW_DWN")


def panel_columns(table: modeling.ModelingTable) -> tuple[str, ...]:
    """Selects rainfall, temperature and radiation in each phase.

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


def baseline_specs() -> list[base.ModelSpec]:
    """Lists the baselines that use the history.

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


def history_specs(
    table: modeling.ModelingTable,
    create_ridge: Callable[[], base.Model] = learners.Ridge,
    create_lgbm: Callable[[], base.Model] = learners.Lgbm,
) -> list[base.ModelSpec]:
    """Lists the models that measure what climate adds to the history.

    Args:
        table: Modeling table.
        create_ridge: Creates the ridge regression.
        create_lgbm: Creates the LightGBM model.

    Returns:
        Each model without and with climate.
    """
    history = table.columns(blocks.HISTORY)
    return [
        base.ModelSpec(RIDGE_HISTORY, create_ridge, history),
        base.ModelSpec(
            RIDGE_HISTORY_CLIMATE,
            create_ridge,
            table.columns(blocks.HISTORY, blocks.CLIMATE),
        ),
        base.ModelSpec(LGBM_HISTORY, create_lgbm, history),
        base.ModelSpec(
            LGBM_HISTORY_CLIMATE,
            create_lgbm,
            table.columns(blocks.HISTORY, blocks.CLIMATE, blocks.ENSO),
        ),
    ]


def climate_only_spec(table: modeling.ModelingTable) -> base.ModelSpec:
    """Describes the model without history.

    Args:
        table: Modeling table.

    Returns:
        LightGBM with climate, its long-term mean and ENSO.
    """
    return base.ModelSpec(
        LGBM_CLIMATE,
        learners.Lgbm,
        table.columns(blocks.CLIMATE, blocks.CLIMATOLOGY, blocks.ENSO),
    )


def panel_spec(table: modeling.ModelingTable) -> base.ModelSpec:
    """Describes the fixed effects panel.

    Args:
        table: Modeling table.

    Returns:
        The panel with its climate variables.
    """
    return base.ModelSpec(
        PANEL_CLIMATE, panel.FixedEffectsPanel, ("code", *panel_columns(table))
    )


def no_history_specs(table: modeling.ModelingTable) -> list[base.ModelSpec]:
    """Lists the models for places without yield records of their own.

    Args:
        table: Modeling table.

    Returns:
        Each model without and with climate, and the baseline.
    """
    location = table.columns(blocks.LOCATION)
    return [
        base.ModelSpec(TRAINING_MEAN, baselines.TrainingMean, location),
        base.ModelSpec(RIDGE_LOCATION, learners.Ridge, location),
        base.ModelSpec(
            RIDGE_LOCATION_CLIMATE,
            learners.Ridge,
            table.columns(blocks.LOCATION, blocks.CLIMATE),
        ),
        base.ModelSpec(LGBM_LOCATION, learners.Lgbm, location),
        base.ModelSpec(
            LGBM_LOCATION_CLIMATE,
            learners.Lgbm,
            table.columns(blocks.LOCATION, blocks.CLIMATE, blocks.ENSO),
        ),
        climate_only_spec(table),
    ]
