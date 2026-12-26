"""First section of the report: the answers to the questions."""

import pandas as pd

from src.config import settings
from src.services.experiments import base
from src.services.experiments import other_data
from src.services.publishing.report import forecast
from src.services.publishing.report import formatting
from src.services.publishing.report import results as results_lib


def render(results: results_lib.Results) -> str:
    """Writes the answers and how to read the figures.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    return "\n\n".join((
        "# Coffee and cocoa yields in Colombia: results",
        "1. **How much does climate add?** " + climate_answer(results),
        "2. **Which other data help?** " + other_data_answer(results),
        "3. **Does location help to choose where to sow?** "
        + location_answer(results),
        "4. **Can the next years be forecast?** " + forecast.answer(results),
        "R² measures how much of the yield differences is predicted: 1 is "
        "perfect and 0 is the same as always predicting the mean. 95% CI "
        "is the confidence interval. A contribution only counts as proven "
        "when its interval does not include zero.",
    ))


def climate_answer(results: results_lib.Results) -> str:
    """Answers question 1.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    rows = {
        (crop, model): results.climate(crop, model)
        for crop in settings.CROPS
        for model in results_lib.CLIMATE_MODELS
    }
    if any(row["ci_low"] > 0 for row in rows.values()):
        opening = (
            "Something, in at least one crop, when predicting future years."
        )
    else:
        opening = "Nothing that can be proven when predicting future years."
    parts = [
        f"{crop} {formatting.with_interval(rows[crop, 'ridge'])} with ridge "
        f"and {formatting.with_interval(rows[crop, 'LightGBM'])} with LightGBM"
        for crop in settings.CROPS
    ]
    return (
        f"{opening} Change in R² when climate is added to the history of the "
        f"municipality: {'; '.join(parts)}."
    )


def other_data_answer(results: results_lib.Results) -> str:
    """Answers question 2.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    row = results.federation(other_data.RULE)
    without = formatting.number(row["r2_without"])
    with_block = formatting.number(row["r2_with"])
    return (
        f"{helpful_blocks(results)} In coffee, correcting the previous year's "
        "value with the national production published by the Federation "
        f"changes R² from {without} to {with_block}: "
        f"{formatting.with_interval(row)}. It corrects the level of the "
        "country in that year, it does not tell municipalities apart, and part "
        "of it may come from the EVA being adjusted to that figure. "
        f"{_federation_in_models(results)}"
    )


def _federation_in_models(results: results_lib.Results) -> str:
    """Describes the models with history that also get national production.

    Args:
        results: Delivered results.

    Returns:
        A sentence.
    """
    rows = {
        "ridge": results.federation("ridge"),
        "LightGBM": results.federation("lgbm"),
    }
    proven = [model for model, row in rows.items() if row["ci_low"] > 0]
    if proven:
        opening = f"Added to the models, it improves {' and '.join(proven)}"
    else:
        opening = "Added to the models, there is no provable improvement"
    parts = [
        f"{model} {formatting.with_interval(row)}"
        for model, row in rows.items()
    ]
    return f"{opening}: {'; '.join(parts)}."


def helpful_blocks(results: results_lib.Results) -> str:
    """Lists the blocks whose interval is above zero with both models.

    Args:
        results: Delivered results.

    Returns:
        A sentence.
    """
    table = formatting.select(results["other_data"], subset=base.ALL)
    phrases = []
    for crop in settings.CROPS:
        positive = table[(table["crop"] == crop) & (table["ci_low"] > 0)]
        times = positive["block"].value_counts()
        both = sorted(times.index[times == table["model"].nunique()])
        phrases.append(f"in {crop}, {', '.join(both) or 'none'}")
    return (
        "Blocks that improve the prediction of future years with both models: "
        f"{'; '.join(phrases)}."
    )


def location_answer(results: results_lib.Results) -> str:
    """Answers question 3.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    phrases = []
    for crop in settings.CROPS:
        row = results.neighbors(crop)
        ranks = row["spearman_ci_low"] > 0
        if not ranks:
            verdict = "the neighbors do not help to choose"
        elif row["r2"] <= 0:
            verdict = (
                "only as rough guidance: it ranks zones but misses the level"
            )
        else:
            verdict = "yes, with the accuracy shown here"
        phrases.append(
            f"In {crop}, {verdict}. Rank correlation "
            f"{formatting.rank_with_interval(row)}, "
            f"R² {formatting.number(row['r2'])}; the municipalities marked as "
            f"high yielded {formatting.number(row['high_tercile'])} times the "
            "national mean and those marked as low, "
            f"{formatting.number(row['low_tercile'])}."
        )
        if not ranks:
            phrases.append(_best_alternative(results.location_tests(crop)))
    return (
        f"Test: decide with {results.old_period} from the ten neighboring "
        f"municipalities and look at what happened in {results.new_period}. "
        + " ".join(phrases)
    )


def _best_alternative(tests: pd.DataFrame) -> str:
    """Describes the best ranking among the models other than the neighbors.

    Args:
        tests: Location tests of a crop.

    Returns:
        One or more sentences.
    """
    best = tests.sort_values("spearman", ascending=False).iloc[0]
    if best["spearman_ci_low"] <= 0:
        return "No other location model ranked the zones."
    return (
        f"The best of the other models ({best['model']}) barely ranks: "
        f"{formatting.rank_with_interval(best)}, with "
        f"{formatting.number(best['high_tercile'])} against "
        f"{formatting.number(best['low_tercile'])}. It is a weak signal, "
        "picked among several models, and is not enough to choose a site."
    )
