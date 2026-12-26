"""Write the first section of the report: the answers to the questions."""

import pandas as pd

from src.config import settings
from src.services.experiments import base
from src.services.experiments import other_data
from src.services.publishing.report import forecast
from src.services.publishing.report import formatting
from src.services.publishing.report import languages
from src.services.publishing.report import results as results_lib


def render(results: results_lib.Results) -> str:
    """Write the answers and how to read the figures.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    return "\n\n".join((
        "# Coffee and cocoa yields in Colombia: results",
        "1. **How much does climate add?** " + answer_climate(results),
        "2. **Which other data help?** " + answer_other_data(results),
        "3. **Does location help to choose where to sow?** "
        + answer_location(results),
        "4. **Can the next years be forecast?** " + forecast.answer(results),
        "R² measures how much of the yield differences is predicted: 1 is "
        "perfect and 0 is the same as always predicting the mean. 95% CI "
        "is the confidence interval. A contribution only counts as proven "
        "when its interval does not include zero.",
    ))


def answer_climate(
    results: results_lib.Results,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Answer question 1.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Markdown text.
    """
    rows = {
        (crop, model): results.find_climate(crop, model)
        for crop in settings.CROPS
        for model in results_lib.CLIMATE_MODELS
    }
    if any(row["ci_low"] > 0 for row in rows.values()):
        opening = language.say(
            "Something, in at least one crop, when predicting future years."
        )
    else:
        opening = language.say(
            "Nothing that can be proven when predicting future years."
        )
    parts = [
        language.say(
            "{crop} {ridge} with ridge and {lightgbm} with LightGBM",
            crop=language.name(crop),
            ridge=formatting.format_with_interval(
                rows[crop, "ridge"], language=language
            ),
            lightgbm=formatting.format_with_interval(
                rows[crop, "LightGBM"], language=language
            ),
        )
        for crop in settings.CROPS
    ]
    changes = language.say(
        "Change in R² when climate is added to the history of the "
        "municipality: {parts}.",
        parts="; ".join(parts),
    )
    return f"{opening} {changes}"


def answer_other_data(
    results: results_lib.Results,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Answer question 2.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Markdown text.
    """
    row = results.find_federation(other_data.RULE)
    correction = language.say(
        "In coffee, correcting the previous year's value with the national "
        "production published by the Federation changes R² from {without} to "
        "{with_block}: {change}. It corrects the level of the country in that "
        "year, it does not tell municipalities apart, and part of it may come "
        "from the EVA being adjusted to that figure.",
        without=formatting.format_number(row["r2_without"], language=language),
        with_block=formatting.format_number(row["r2_with"], language=language),
        change=formatting.format_with_interval(row, language=language),
    )
    return " ".join((
        list_helpful_blocks(results, language),
        correction,
        _describe_federation_models(results, language),
    ))


def _describe_federation_models(
    results: results_lib.Results,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Describe the models with history that also get national production.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        A sentence.
    """
    rows = {
        "ridge": results.find_federation("ridge"),
        "LightGBM": results.find_federation("lgbm"),
    }
    parts = "; ".join(
        f"{model} {formatting.format_with_interval(row, language=language)}"
        for model, row in rows.items()
    )
    proven = [model for model, row in rows.items() if row["ci_low"] > 0]
    if len(proven) == len(rows):
        return language.say(
            "Added to the models, it improves ridge and LightGBM: {parts}.",
            parts=parts,
        )
    if proven:
        return language.say(
            "Added to the models, it improves {model}: {parts}.",
            model=proven[0],
            parts=parts,
        )
    return language.say(
        "Added to the models, there is no provable improvement: {parts}.",
        parts=parts,
    )


def list_helpful_blocks(
    results: results_lib.Results,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """List the blocks whose interval is above zero with both models.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        A sentence.
    """
    table = formatting.select(results["other_data"], subset=base.ALL)
    phrases = []
    for crop in settings.CROPS:
        positive = table[(table["crop"] == crop) & (table["ci_low"] > 0)]
        times = positive["block"].value_counts()
        both = sorted(times.index[times == table["model"].nunique()])
        blocks = ", ".join(map(language.name, both))
        phrases.append(
            language.say(
                "in {crop}, {items}",
                crop=language.name(crop),
                items=blocks or language.say("none"),
            )
        )
    return language.say(
        "Blocks that improve the prediction of future years with both models: "
        "{crops}.",
        crops="; ".join(phrases),
    )


def answer_location(
    results: results_lib.Results,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Answer question 3.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Markdown text.
    """
    phrases = []
    for crop in settings.CROPS:
        row = results.find_neighbors(crop)
        ranks = row["spearman_ci_low"] > 0
        if not ranks:
            verdict = language.say("the neighbors do not help to choose")
        elif row["r2"] <= 0:
            verdict = language.say(
                "only as rough guidance: it ranks zones but misses the level"
            )
        else:
            verdict = language.say("yes, with the accuracy shown here")
        phrases.append(
            language.say(
                "In {crop}, {verdict}. Rank correlation {rank}, R² {r2}; the "
                "municipalities marked as high yielded {high} times the "
                "national mean and those marked as low, {low}.",
                crop=language.name(crop),
                verdict=verdict,
                rank=formatting.format_rank(row, language),
                r2=formatting.format_number(row["r2"], language=language),
                high=formatting.format_number(
                    row["high_tercile"], language=language
                ),
                low=formatting.format_number(
                    row["low_tercile"], language=language
                ),
            )
        )
        if not ranks:
            tests = results.find_location_tests(crop)
            phrases.append(_describe_best_alternative(tests, language))
    test = language.say(
        "Test: decide with {old} from the ten neighboring municipalities and "
        "look at what happened in {new}.",
        old=results.old_period,
        new=results.new_period,
    )
    return " ".join((test, *phrases))


def _describe_best_alternative(
    tests: pd.DataFrame, language: languages.Language
) -> str:
    """Describe the best ranking among the models other than the neighbors.

    Args:
        tests: Location tests of a crop.
        language: Language of the text.

    Returns:
        One or more sentences.
    """
    best = tests.sort_values("spearman", ascending=False).iloc[0]
    if best["spearman_ci_low"] <= 0:
        return language.say("No other location model ranked the zones.")
    return language.say(
        "The best of the other models ({model}) barely ranks: {rank}, with "
        "{high} against {low}. It is a weak signal, picked among several "
        "models, and is not enough to choose a site.",
        model=language.name(best["model"]),
        rank=formatting.format_rank(best, language),
        high=formatting.format_number(best["high_tercile"], language=language),
        low=formatting.format_number(best["low_tercile"], language=language),
    )
