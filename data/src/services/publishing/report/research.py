"""Write the research: how the data were obtained, cleaned and studied.

The text is in `research.md` and, in Spanish, in `research.es.md`, next to this
module. Every result that they give is filled in here from the delivered tables.
"""

import pandas as pd

from src.config import settings
from src.config import units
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
from src.services.publishing.report import languages
from src.services.publishing.report import results as results_lib
from src.services.publishing.report import sections
from src.services.publishing.report import training
from src.transforms.eva import cleaning

# Score this much by guessing between two municipalities.
_GUESS_SCORE = 50


def render(
    results: results_lib.Results,
    samples: pd.DataFrame,
    language: languages.Language,
) -> str:
    """Fill in the text of the research with the results.

    Args:
        results: Delivered results.
        samples: Result of `training.read_samples`.
        language: Language of the document.

    Returns:
        Markdown text.
    """
    lgbm = learners.LgbmParams()
    return language.template.read_text(encoding="utf-8").format(
        first_year=results.first_year,
        last_year=results.last_year,
        n_years=results.last_year - results.first_year + 1,
        first_test_year=settings.FIRST_TEST_YEAR,
        n_test_years=results.last_year - settings.FIRST_TEST_YEAR + 1,
        max_yield=language.format_figure(f"{settings.MAX_YIELD_T_HA:g}"),
        trees=lgbm.trees,
        leaves=lgbm.leaves,
        min_leaf=lgbm.min_leaf_samples,
        ridge_alpha=language.format_figure(f"{learners.RIDGE_ALPHA:g}"),
        nominal=ranges.NOMINAL_PCT,
        inner_nominal=ranges.INNER_NOMINAL_PCT,
        min_tested_years=horizons.MIN_TESTED_YEARS,
        min_coverage=horizons.MIN_COVERAGE_PCT,
        download_problems=_download_problems(results, language),
        climate=answers.answer_climate(results, language),
        climate_short=_summarize_climate(results, language),
        climate_placebo=sections.compare_placebo(results["placebo"], language),
        other_short=_summarize_other_data(results, language),
        other_data=answers.answer_other_data(results, language),
        location=answers.answer_location(results, language),
        location_short=_summarize_location(results, language),
        forecast=forecast.answer(results, language),
        reach=forecast.describe_reach(results, language),
        horizons=forecast.build_horizons_table(results, language),
        min_clear=comparisons.MIN_CLEAR_PCT,
        min_slight=comparisons.MIN_SLIGHT_PCT,
        **_summarize_comparison(results, language),
        **_count_records(results, language),
        **_compare_federation(results, language),
        **_audit(results, language),
        **_compare_models(results["metrics"], language),
        **training.render(results, samples, language),
        **_describe_hyperparameters(language),
    )


def _describe_hyperparameters(language: languages.Language) -> dict[str, str]:
    """List the variants of the models and the seed.

    Args:
        language: Language of the text.

    Returns:
        Texts by name.
    """
    default = learners.LgbmParams()
    versions = {"used": default, **learners.LGBM_VARIANTS}
    penalties = {"used": learners.RIDGE_ALPHA, **learners.RIDGE_VARIANTS}
    return {
        "seed": str(settings.SEED),
        "lgbm_table": formatting.build_markdown_table(
            map(
                language.name,
                ("LightGBM", "Trees", "Leaves", "Fewest rows in a leaf"),
            ),
            [
                (language.name(name), p.trees, p.leaves, p.min_leaf_samples)
                for name, p in versions.items()
            ],
        ),
        "ridge_penalties": ", ".join(
            f"{language.format_figure(f'{value:g}')} ({language.name(name)})"
            for name, value in penalties.items()
        ),
    }


def _download_problems(
    results: results_lib.Results, language: languages.Language
) -> str:
    """Tell which sources failed in the last download.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        A sentence.
    """
    if not results.unavailable and not results.stale:
        return language.say(
            "In the last run, every source was downloaded without problems."
        )
    parts = []
    if results.unavailable:
        names = ", ".join(map(language.name, results.unavailable))
        parts.append(language.say("not available, {names}", names=names))
    if results.stale:
        files = ", ".join(results.stale)
        parts.append(language.say("earlier copy used, {files}", files=files))
    return language.say(
        "Problems in the last run: {parts}.", parts="; ".join(parts)
    )


def _summarize_climate(
    results: results_lib.Results, language: languages.Language
) -> str:
    """Tell in one sentence whether climate improves future years.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        A sentence.
    """
    proven = [
        language.say(
            "{crop} with {model}", crop=language.name(crop), model=model
        )
        for crop in settings.CROPS
        for model in results_lib.CLIMATE_MODELS
        if results.find_climate(crop, model)["ci_low"] > 0
    ]
    if proven:
        return language.say(
            "it improves the prediction of {cases}.", cases=", ".join(proven)
        )
    return language.say(
        "no improvement in future years could be proven for coffee or cocoa, "
        "with either of the two models."
    )


def _summarize_other_data(
    results: results_lib.Results, language: languages.Language
) -> str:
    """Tell in one or two sentences which other data help.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Text without a capital at the start.
    """
    blocks = answers.list_helpful_blocks(results, language)
    row = results.find_federation(other_data.RULE)
    correction = language.say(
        "Correcting the coffee yield of the previous year with the national "
        "production of the Federation changes R² by {change}.",
        change=formatting.format_with_interval(row, language=language),
    )
    return f"{blocks[0].lower()}{blocks[1:]} {correction}"


def _summarize_location(
    results: results_lib.Results, language: languages.Language
) -> str:
    """Tell in one sentence whether the neighbors rank the zones.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        A sentence.
    """
    parts = []
    for crop in settings.CROPS:
        row = results.find_neighbors(crop)
        name = language.name(crop)
        if row["spearman_ci_low"] <= 0:
            part = language.say(
                "in {crop}, the ten nearest municipalities cannot be proven "
                "to put the zones in order",
                crop=name,
            )
        elif row["r2"] <= 0:
            part = language.say(
                "in {crop}, the ten nearest municipalities put the zones in "
                "order, but do not get their level right",
                crop=name,
            )
        else:
            part = language.say(
                "in {crop}, the ten nearest municipalities give the order and "
                "the level of the zones",
                crop=name,
            )
        parts.append(part)
    return "; ".join(parts) + "."


def _summarize_comparison(
    results: results_lib.Results, language: languages.Language
) -> dict[str, str]:
    """Summarize the test of which of two municipalities yields more.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    table = comparison.select_shown(results, "comparison_validation")
    own = formatting.select(table, figures=comparisons.OWN_FIGURES)
    everything = formatting.select(table, figures=comparisons.ALL_FIGURES)
    better = own[own["change_ci_low"] > 0]
    verdict = (
        language.say(
            "the model is provably better in: {cases}.",
            cases=_list_horizons(better, language),
        )
        if len(better)
        else language.say(
            "the model is not proven to choose better. Its scores tell how "
            "much the past separates two municipalities, not that it adds "
            "something."
        )
    )
    lists = {
        "comparison_supported": own[own["score_ci_low"] > _GUESS_SCORE],
        "comparison_better": better,
        "comparison_worse": own[own["change_ci_high"] < 0],
        "comparison_worse_all": everything[everything["change_ci_high"] < 0],
        "no_lower_risk": own[~own["floor_supported"]],
        "no_potential": own[~own["ceiling_supported"]],
    }
    return {
        "comparison_verdict": verdict,
        "comparison_table": _build_comparison_table(own, language),
        **{
            name: _list_horizons(rows, language) for name, rows in lists.items()
        },
    }


def _build_comparison_table(
    own: pd.DataFrame, language: languages.Language
) -> str:
    """List the scores of the forecast and of the simple rule.

    Args:
        own: Tests that leave out the copied and adjusted yields.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    return formatting.build_markdown_table(
        map(
            language.name,
            (
                "Crop",
                "Years ahead",
                "Tested years",
                "Score of the forecast",
                "Score of the simple rule",
                "Favorite named",
            ),
        ),
        [
            (
                language.name(row["crop"]),
                row["years_ahead"],
                row["tested_years"],
                formatting.format_with_interval(
                    row, "score", "score_", 1, language
                ),
                formatting.format_number(row["last_yield_score"], 1, language),
                language.name("yes" if row["favorite_supported"] else "no"),
            )
            for _, row in own.iterrows()
        ],
    )


def _list_horizons(rows: pd.DataFrame, language: languages.Language) -> str:
    """List crops and years ahead.

    Args:
        rows: Rows with the columns `crop` and `years_ahead`.
        language: Language of the text.

    Returns:
        The list, or "none".
    """
    names = [
        language.say(
            "{crop} at {n} year"
            if row["years_ahead"] == 1
            else "{crop} at {n} years",
            crop=language.name(row["crop"]),
            n=row["years_ahead"],
        )
        for _, row in rows.iterrows()
    ]
    return ", ".join(names) or language.say("none")


def _count_records(
    results: results_lib.Results, language: languages.Language
) -> dict[str, str]:
    """Count the records before and after the cleaning.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    valid = results["national_series"].groupby("crop")["municipalities"].sum()
    excluded = results["excluded_records"]
    total = int(valid.sum()) + len(excluded)
    counts = excluded.groupby(["reason", "crop"]).size()
    rows = [
        (
            language.name(text).capitalize(),
            *(counts.get((reason, crop), 0) for crop in settings.CROPS),
        )
        for reason, text in sections.REASONS.items()
    ]
    crops = [language.name(crop).capitalize() for crop in settings.CROPS]

    def format_count(value: int) -> str:
        """Format a count in the language of the text.

        Args:
            value: Count.

        Returns:
            The formatted count.
        """
        return formatting.format_count(value, language)

    return {
        "valid_records": format_count(valid.sum()),
        "valid_coffee": format_count(valid[settings.COFFEE]),
        "valid_cocoa": format_count(valid[settings.COCOA]),
        "total_records": format_count(total),
        "excluded_records": format_count(len(excluded)),
        "excluded_pct": formatting.format_number(
            units.PERCENT * len(excluded) / total, 1, language
        ),
        "excluded_table": formatting.build_markdown_table(
            (language.name("Reason"), *crops), rows
        ),
        "scale_cases": _list_scale_cases(excluded, language),
        "above_maximum": str(
            (excluded["reason"] == cleaning.ABOVE_MAXIMUM).sum()
        ),
        "outliers": str(len(results["outliers"])),
    }


def _list_scale_cases(
    excluded: pd.DataFrame, language: languages.Language
) -> str:
    """List the departments and years with yields multiplied by about 10.

    Args:
        excluded: Discarded records.
        language: Language of the text.

    Returns:
        The list, or "none".
    """
    errors = excluded[excluded["reason"] == cleaning.SCALE_ERROR]
    groups = (
        errors
        .assign(department=errors["code"].str[: units.DEPARTMENT_DIGITS])
        .groupby(["crop", "department", "year"])
        .size()
        .reset_index(name="n")
    )
    cases = [
        language.say(
            "{crop}, department {department}, {year} ({n} records)",
            crop=language.name(row["crop"]),
            department=row["department"],
            year=row["year"],
            n=row["n"],
        )
        for _, row in groups.iterrows()
    ]
    return "; ".join(cases) or language.say("none")


def _compare_federation(
    results: results_lib.Results, language: languages.Language
) -> dict[str, str]:
    """Compare the coffee totals of the EVA and the Federation.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    ratio = (
        results["eva_vs_federation"]
        .dropna()
        .set_index("year")["eva_federation_ratio"]
    )
    before = ratio[ratio.index < other_data.FIRST_MATCHING_YEAR]
    since = ratio[ratio.index >= other_data.FIRST_MATCHING_YEAR]
    return {
        "ratio_low_before": formatting.format_number(
            before.min(), language=language
        ),
        "ratio_high_before": formatting.format_number(
            before.max(), language=language
        ),
        "ratio_low_since": formatting.format_number(
            since.min(), language=language
        ),
        "ratio_high_since": formatting.format_number(
            since.max(), language=language
        ),
    }


def _audit(
    results: results_lib.Results, language: languages.Language
) -> dict[str, str]:
    """Summarize the repeated and adjusted yields.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    audit = results["audit_by_year"]
    worst = audit.sort_values("pct_repeats_yield").iloc[-1]
    first_new = settings.LAST_YEAR_OLD_SERIES + 1
    texts = {
        "repeats_worst": language.say(
            "{year} in {crop}, with {pct}%",
            year=worst["year"],
            crop=language.name(worst["crop"]),
            pct=formatting.format_number(
                worst["pct_repeats_yield"], 0, language
            ),
        )
    }
    for crop in settings.CROPS:
        own = audit[audit["crop"] == crop].set_index("year")
        correlation = own["previous_year_correlation"]
        texts |= {
            f"repeats_{crop}": formatting.format_number(
                own["pct_repeats_yield"].mean(), 0, language
            ),
            f"correlation_2019_{crop}": formatting.format_number(
                correlation[first_new], language=language
            ),
            f"correlation_{crop}": formatting.format_number(
                correlation.drop(first_new).mean(), language=language
            ),
        }
    return texts | {
        "adjusted_years": training.list_adjusted_years(results, language)
    }


def _compare_models(
    metrics: pd.DataFrame, language: languages.Language
) -> dict[str, str]:
    """Compare the ways to split the data.

    Args:
        metrics: Metrics table.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    rows = formatting.select(metrics, model=model_specs.LGBM_CLIMATE)
    r2 = rows.set_index(["crop", "scheme"])["r2"]
    parts = [
        language.say(
            "in {crop}, {random} with the random split and {future} in future "
            "years",
            crop=language.name(crop),
            random=formatting.format_number(
                r2[crop, schemes.RANDOM_SPLIT], language=language
            ),
            future=formatting.format_number(
                r2[crop, schemes.FUTURE_YEARS], language=language
            ),
        )
        for crop in settings.CROPS
    ]
    pairs = rows[rows["scheme"] == schemes.RANDOM_SPLIT]["n"].sum()
    return {
        "pairs": formatting.format_count(pairs, language),
        "random_split": "; ".join(parts),
    }
