"""Writes RESEARCH.md: how the data were obtained, cleaned and studied.

The text is in `research.md`, next to this module, and every result that it
gives is filled in here from the delivered tables.
"""

import pathlib

import pandas as pd

from src.config import settings
from src.modeling.evaluation import ranges
from src.modeling.evaluation import schemes
from src.modeling.models import learners
from src.services.experiments import comparisons
from src.services.experiments import horizons
from src.services.experiments import model_specs
from src.services.experiments import other_data
from src.services.publishing.report import answers
from src.services.publishing.report import comparison
from src.services.publishing.report import forecast
from src.services.publishing.report import formatting
from src.services.publishing.report import results as results_lib
from src.services.publishing.report import sections
from src.services.publishing.report import training
from src.transforms.eva import cleaning

_TEMPLATE = pathlib.Path(__file__).with_name("research.md")
_FIRST_MATCHING_YEAR = 2013


def render(results: results_lib.Results, samples: pd.DataFrame) -> str:
    """Fills in the text of the research with the results.

    Args:
        results: Delivered results.
        samples: Result of `training.read_samples`.

    Returns:
        Markdown text.
    """
    lgbm = learners.LgbmParams()
    return _TEMPLATE.read_text(encoding="utf-8").format(
        first_year=results.first_year,
        last_year=results.last_year,
        n_years=results.last_year - results.first_year + 1,
        first_test_year=settings.FIRST_TEST_YEAR,
        n_test_years=results.last_year - settings.FIRST_TEST_YEAR + 1,
        max_yield=f"{settings.MAX_YIELD_T_HA:g}",
        trees=lgbm.trees,
        leaves=lgbm.leaves,
        min_leaf=lgbm.min_leaf_samples,
        ridge_alpha=f"{learners.RIDGE_ALPHA:g}",
        nominal=ranges.NOMINAL_PCT,
        inner_nominal=ranges.INNER_NOMINAL_PCT,
        min_tested_years=horizons.MIN_TESTED_YEARS,
        min_coverage=horizons.MIN_COVERAGE_PCT,
        download_problems=_download_problems(results),
        climate=answers.climate_answer(results),
        climate_short=_climate_short(results),
        climate_placebo=sections.placebo(results["placebo"]),
        other_short=_other_data_short(results),
        other_data=answers.other_data_answer(results),
        location=answers.location_answer(results),
        location_short=_location_short(results),
        forecast=forecast.answer(results),
        reach=forecast.reach(results),
        horizons=forecast.horizons_table(results),
        min_clear=comparisons.MIN_CLEAR_PCT,
        min_slight=comparisons.MIN_SLIGHT_PCT,
        **_comparison(results),
        **_records(results),
        **_federation(results),
        **_audit(results),
        **_models(results["metrics"]),
        **training.render(results, samples),
        **_hyperparameters(),
    )


def _hyperparameters() -> dict[str, str]:
    """Lists the variants of the models and the seed.

    Returns:
        Texts by name.
    """
    default = learners.LgbmParams()
    versions = {"used": default, **learners.LGBM_VARIANTS}
    penalties = {"used": learners.RIDGE_ALPHA, **learners.RIDGE_VARIANTS}
    return {
        "seed": str(settings.SEED),
        "lgbm_table": formatting.markdown_table(
            ("LightGBM", "Trees", "Leaves", "Fewest rows in a leaf"),
            [
                (name, p.trees, p.leaves, p.min_leaf_samples)
                for name, p in versions.items()
            ],
        ),
        "ridge_penalties": ", ".join(
            f"{value:g} ({name})" for name, value in penalties.items()
        ),
    }


def _download_problems(results: results_lib.Results) -> str:
    """Tells which sources failed in the last download.

    Args:
        results: Delivered results.

    Returns:
        A sentence.
    """
    if not results.unavailable and not results.stale:
        return "In the last run, every source was downloaded without problems."
    parts = []
    if results.unavailable:
        parts.append(f"not available, {', '.join(results.unavailable)}")
    if results.stale:
        parts.append(f"earlier copy used, {', '.join(results.stale)}")
    return f"Problems in the last run: {'; '.join(parts)}."


def _climate_short(results: results_lib.Results) -> str:
    """Tells in one sentence whether climate improves future years.

    Args:
        results: Delivered results.

    Returns:
        A sentence.
    """
    proven = [
        f"{crop} with {model}"
        for crop in settings.CROPS
        for model in results_lib.CLIMATE_MODELS
        if results.climate(crop, model)["ci_low"] > 0
    ]
    if proven:
        return f"it improves the prediction of {', '.join(proven)}."
    return (
        "no improvement in future years could be proven for coffee or cocoa, "
        "with either of the two models."
    )


def _other_data_short(results: results_lib.Results) -> str:
    """Tells in one or two sentences which other data help.

    Args:
        results: Delivered results.

    Returns:
        Text without a capital at the start.
    """
    blocks = answers.helpful_blocks(results)
    row = results.federation(other_data.RULE)
    change = formatting.with_interval(row)
    return (
        f"{blocks[0].lower()}{blocks[1:]} Correcting the coffee yield of the "
        "previous year with the national production of the Federation changes "
        f"R² by {change}."
    )


def _location_short(results: results_lib.Results) -> str:
    """Tells in one sentence whether the neighbors rank the zones.

    Args:
        results: Delivered results.

    Returns:
        A sentence.
    """
    parts = []
    for crop in settings.CROPS:
        row = results.neighbors(crop)
        if row["spearman_ci_low"] <= 0:
            verdict = "cannot be proven to put the zones in order"
        elif row["r2"] <= 0:
            verdict = "put the zones in order, but do not get their level right"
        else:
            verdict = "give the order and the level of the zones"
        parts.append(f"in {crop}, the ten nearest municipalities {verdict}")
    return "; ".join(parts) + "."


def _comparison(results: results_lib.Results) -> dict[str, str]:
    """Summarizes the test of which of two municipalities yields more.

    Args:
        results: Delivered results.

    Returns:
        Texts by name.
    """
    table = comparison.shown(results, "comparison_validation")
    own = formatting.select(table, figures=comparisons.OWN_FIGURES)
    everything = formatting.select(table, figures=comparisons.ALL_FIGURES)
    better = own[own["change_ci_low"] > 0]
    verdict = (
        f"the model is provably better in: {_horizons(better)}."
        if len(better)
        else "the model is not proven to choose better. Its scores tell how "
        "much the past separates two municipalities, not that it adds "
        "something."
    )
    return {
        "comparison_verdict": verdict,
        "comparison_supported": _horizons(own[own["score_ci_low"] > 50]),
        "comparison_table": formatting.markdown_table(
            (
                "Crop",
                "Years ahead",
                "Tested years",
                "Score of the forecast",
                "Score of the simple rule",
                "Favorite named",
            ),
            [
                (
                    row["crop"],
                    row["years_ahead"],
                    row["tested_years"],
                    formatting.with_interval(row, "score", "score_", 1),
                    formatting.number(row["last_yield_score"], 1),
                    "yes" if row["favorite_supported"] else "no",
                )
                for _, row in own.iterrows()
            ],
        ),
        "comparison_better": _horizons(better),
        "comparison_worse": _horizons(own[own["change_ci_high"] < 0]),
        "comparison_worse_all": _horizons(
            everything[everything["change_ci_high"] < 0]
        ),
        "no_lower_risk": _horizons(own[~own["floor_supported"]]),
        "no_potential": _horizons(own[~own["ceiling_supported"]]),
    }


def _horizons(rows: pd.DataFrame) -> str:
    """Lists crops and years ahead.

    Args:
        rows: Rows with the columns `crop` and `years_ahead`.

    Returns:
        The list, or "none".
    """
    names = [
        f"{row['crop']} at {row['years_ahead']} "
        f"{'year' if row['years_ahead'] == 1 else 'years'}"
        for _, row in rows.iterrows()
    ]
    return ", ".join(names) or "none"


def _records(results: results_lib.Results) -> dict[str, str]:
    """Counts the records before and after the cleaning.

    Args:
        results: Delivered results.

    Returns:
        Texts by name.
    """
    valid = results["national_series"].groupby("crop")["municipalities"].sum()
    excluded = results["excluded_records"]
    total = int(valid.sum()) + len(excluded)
    counts = excluded.groupby(["reason", "crop"]).size()
    rows = [
        (
            text.capitalize(),
            *(counts.get((reason, crop), 0) for crop in settings.CROPS),
        )
        for reason, text in sections.REASONS.items()
    ]
    errors = excluded[excluded["reason"] == cleaning.SCALE_ERROR]
    groups = (
        errors
        .assign(department=errors["code"].str[:2])
        .groupby(["crop", "department", "year"])
        .size()
        .reset_index(name="n")
    )
    cases = [
        f"{row['crop']}, department {row['department']}, {row['year']} "
        f"({row['n']} records)"
        for _, row in groups.iterrows()
    ]
    return {
        "valid_records": f"{valid.sum():,}",
        "valid_coffee": f"{valid[settings.COFFEE]:,}",
        "valid_cocoa": f"{valid[settings.COCOA]:,}",
        "total_records": f"{total:,}",
        "excluded_records": f"{len(excluded):,}",
        "excluded_pct": formatting.number(100 * len(excluded) / total, 1),
        "excluded_table": formatting.markdown_table(
            ("Reason", *(crop.capitalize() for crop in settings.CROPS)), rows
        ),
        "scale_cases": "; ".join(cases) or "none",
        "above_maximum": str(
            (excluded["reason"] == cleaning.ABOVE_MAXIMUM).sum()
        ),
        "outliers": str(len(results["outliers"])),
    }


def _federation(results: results_lib.Results) -> dict[str, str]:
    """Compares the coffee totals of the EVA and the Federation.

    Args:
        results: Delivered results.

    Returns:
        Texts by name.
    """
    ratio = (
        results["eva_vs_federation"]
        .dropna()
        .set_index("year")["eva_federation_ratio"]
    )
    before = ratio[ratio.index < _FIRST_MATCHING_YEAR]
    since = ratio[ratio.index >= _FIRST_MATCHING_YEAR]
    return {
        "ratio_low_before": formatting.number(before.min()),
        "ratio_high_before": formatting.number(before.max()),
        "ratio_low_since": formatting.number(since.min()),
        "ratio_high_since": formatting.number(since.max()),
    }


def _audit(results: results_lib.Results) -> dict[str, str]:
    """Summarizes the repeated and adjusted yields.

    Args:
        results: Delivered results.

    Returns:
        Texts by name.
    """
    audit = results["audit_by_year"]
    worst = audit.sort_values("pct_repeats_yield").iloc[-1]
    first_new = settings.LAST_YEAR_OLD_SERIES + 1
    texts = {
        "repeats_worst": f"{worst['year']} in {worst['crop']}, with "
        f"{formatting.number(worst['pct_repeats_yield'], 0)}%"
    }
    adjusted = []
    for crop in settings.CROPS:
        own = audit[audit["crop"] == crop].set_index("year")
        correlation = own["previous_year_correlation"]
        texts |= {
            f"repeats_{crop}": formatting.number(
                own["pct_repeats_yield"].mean(), 0
            ),
            f"correlation_2019_{crop}": formatting.number(
                correlation[first_new]
            ),
            f"correlation_{crop}": formatting.number(
                correlation.drop(first_new).mean()
            ),
        }
        years = own.index[own["uniform_adjustment"]]
        listed = ", ".join(str(year) for year in years) or "none"
        adjusted.append(f"in {crop}, {listed}")
    return texts | {"adjusted_years": "; ".join(adjusted)}


def _models(metrics: pd.DataFrame) -> dict[str, str]:
    """Compares the ways to split the data.

    Args:
        metrics: Metrics table.

    Returns:
        Texts by name.
    """
    rows = formatting.select(metrics, model=model_specs.LGBM_CLIMATE)
    r2 = rows.set_index(["crop", "scheme"])["r2"]
    parts = [
        f"in {crop}, {formatting.number(r2[crop, schemes.RANDOM_SPLIT])} with "
        "the random split and "
        f"{formatting.number(r2[crop, schemes.FUTURE_YEARS])} in future years"
        for crop in settings.CROPS
    ]
    return {
        "pairs": f"{rows[rows['scheme'] == schemes.RANDOM_SPLIT]['n'].sum():,}",
        "random_split": "; ".join(parts),
    }
