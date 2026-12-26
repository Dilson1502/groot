"""Write the detailed sections of the report, one function each."""

from collections.abc import Mapping
import types

import pandas as pd

from src.config import settings
from src.modeling.evaluation import schemes
from src.services.experiments import base
from src.services.experiments import model_specs
from src.services.experiments import other_data
from src.services.publishing.report import formatting
from src.services.publishing.report import languages
from src.services.publishing.report import results as results_lib
from src.transforms.location import relative_yield

_MIN_OUTLIERS = 10
REASONS: Mapping[str, str] = types.MappingProxyType({
    "no_harvest": "no harvested area",
    "no_production": "no production",
    "scale_error": "department and year with yields multiplied by ~10",
    "above_maximum": f"yield above {settings.MAX_YIELD_T_HA:g} t/ha",
})


def describe_data_quality(results: results_lib.Results) -> str:
    """Describe the problems of the yield records.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    number = formatting.format_number
    excluded = results["excluded_records"]
    ratio = (
        results["eva_vs_federation"]
        .dropna()
        .set_index("year")["eva_federation_ratio"]
    )
    first_match = other_data.FIRST_MATCHING_YEAR
    before = ratio.loc[: first_match - 1]
    since = ratio.loc[first_match:]
    rows = [
        (
            row["crop"],
            row["year"],
            number(row["pct_repeats_yield"], 0),
            number(row["pct_same_factor"], 0),
            number(row["median_factor"]),
            number(row["previous_year_correlation"]),
            "yes" if row["uniform_adjustment"] else "",
        )
        for _, row in results["audit_by_year"].iterrows()
    ]
    counts = (
        excluded
        .assign(reason=excluded["reason"].map(REASONS))
        .groupby(["crop", "reason"])
        .size()
        .reset_index(name="n")
    )
    reasons = [
        f"{row['crop']}, {row['reason']}: {row['n']}"
        for _, row in counts.iterrows()
    ]
    pairs = formatting.select(
        results["metrics"],
        scheme=schemes.RANDOM_SPLIT,
        model=model_specs.LGBM_CLIMATE,
    )["n"].sum()
    return "\n\n".join((
        "## Data quality",
        "The EVA (municipal agricultural evaluations) are the only "
        "municipal source of yields, and they have problems of origin that "
        "cannot be fixed. These limit what any model can learn: a copied "
        'value makes "repeat the previous year" look right.',
        f"- {int(pairs)} pairs of municipality and year with data for the "
        f"previous year are used. {len(excluded)} records were discarded: "
        f"{'; '.join(reasons)}.",
        f"- Coffee: the EVA total was between {number(before.min())} and "
        f"{number(before.max())} times the Federation's in "
        f"{results.first_year}-{first_match - 1}, and between "
        f"{number(since.min())} and {number(since.max())} since "
        f"{first_match}. Both series are in the same "
        'unit, green coffee, although the new one says "parchment".',
        "Percentage of municipalities that repeat the previous year's "
        "yield, percentage that change by the same factor (±1%) and "
        "correlation with the previous year:",
        formatting.build_markdown_table(
            (
                "Crop",
                "Year",
                "% repeats",
                "% same factor",
                "Median factor",
                "Correlation",
                "Uniform adjustment",
            ),
            rows,
        ),
    ))


def detail_climate(results: results_lib.Results) -> str:
    """Detail question 1.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    rows = [
        (
            row["crop"],
            row["scheme"],
            row["subset"],
            row["with_block"],
            formatting.format_number(row["r2_without"]),
            formatting.format_number(row["r2_with"]),
            formatting.format_with_interval(row),
            formatting.interpret_change(row),
        )
        for _, row in results["climate_contribution"].iterrows()
    ]
    return "\n\n".join((
        "## 1. Climate",
        "Models that predict future years (test "
        f"{settings.FIRST_TEST_YEAR}-{results.last_year}, trained only on "
        "earlier years):",
        _list_metrics(results["metrics"], schemes.FUTURE_YEARS),
        "What climate adds in each form of validation:",
        formatting.build_markdown_table(
            (
                "Crop",
                "Validation",
                "Years",
                "Model with climate",
                "R² without",
                "R² with",
                "Change",
                "Reading",
            ),
            rows,
        ),
        "For unseen municipalities, the model does know other "
        "municipalities in the same year. Climate can then help it to "
        "recognize whether the year was good or bad for the country, "
        "which is unknown when predicting a future year.",
        compare_placebo(results["placebo"]),
        _describe_panel(results["panel_fixed_effects"]),
        _show_sensitivity(results["hyperparameter_sensitivity"]),
        _show_random_split(results["metrics"]),
    ))


def _list_metrics(metrics: pd.DataFrame, scheme: str) -> str:
    """List the accuracy of every model.

    Args:
        metrics: Metrics table.
        scheme: Validation scheme to show.

    Returns:
        Markdown table.
    """
    return formatting.build_markdown_table(
        ("Crop", "Model", "n", "R²", "RMSE", "MAE"),
        [
            (
                row["crop"],
                row["model"],
                row["n"],
                formatting.format_number(row["r2"]),
                formatting.format_number(row["rmse"], 3),
                formatting.format_number(row["mae"], 3),
            )
            for _, row in formatting.select(metrics, scheme=scheme).iterrows()
        ],
    )


def compare_placebo(
    table: pd.DataFrame, language: languages.Language = languages.ENGLISH
) -> str:
    """Compare the real climate with the climate of shuffled years.

    Args:
        table: Placebo table. The row without seed has the real climate.
        language: Language of the text.

    Returns:
        One paragraph.
    """
    phrases = []
    for crop in settings.CROPS:
        own = table[table["crop"] == crop]
        actual = own.loc[own["seed"].isna(), "r2"].iloc[0]
        chance = own.loc[own["seed"].notna(), "r2"]
        phrases.append(
            language.say(
                "{crop}, R² {actual} with the real climate and a median of "
                "{median} ({low} to {high}) with shuffled years; the real one "
                "beats {beaten} of {total}",
                crop=language.name(crop),
                actual=formatting.format_number(actual, 3, language),
                median=formatting.format_number(chance.median(), 3, language),
                low=formatting.format_number(chance.min(), 3, language),
                high=formatting.format_number(chance.max(), 3, language),
                beaten=int((chance < actual).sum()),
                total=len(chance),
            )
        )
    return language.say(
        "**Placebo.** Same model with the climate of other years: {parts}.",
        parts="; ".join(phrases),
    )


def _describe_panel(panel: pd.DataFrame) -> str:
    """Separate the national signal of climate from the local one.

    Args:
        panel: Fixed effects table.

    Returns:
        Markdown text.
    """
    rows = [
        (
            row["crop"],
            row["fixed_effects"],
            *(
                formatting.format_number(row[column], 3)
                for column in (
                    "within_r2",
                    "shuffled_r2_median",
                    "shuffled_r2_p95",
                    "p_value",
                )
            ),
        )
        for _, row in panel.iterrows()
    ]
    return "\n\n".join((
        "**Panel: national or local signal.** Share of the in-sample "
        "variation that climate explains. With a year effect, only the "
        "difference between municipalities in the same year remains. "
        "Without beating the shuffled years, there is no signal:",
        formatting.build_markdown_table(
            (
                "Crop",
                "Fixed effects",
                "Within R²",
                "Shuffled, median",
                "Shuffled, 95th percentile",
                "p",
            ),
            rows,
        ),
    ))


def _show_sensitivity(sensitivity: pd.DataFrame) -> str:
    """Show what climate adds with other hyperparameters.

    Args:
        sensitivity: Hyperparameter sensitivity table.

    Returns:
        Markdown text.
    """
    rows = [
        (
            row["crop"],
            row["with_block"],
            row["variant"],
            formatting.format_number(row["r2_without"]),
            formatting.format_number(row["r2_with"]),
            formatting.format_with_interval(row),
        )
        for _, row in sensitivity.iterrows()
    ]
    return "\n\n".join((
        "**Other hyperparameters.** What climate adds in future years:",
        formatting.build_markdown_table(
            ("Crop", "Model", "Variant", "R² without", "R² with", "Change"),
            rows,
        ),
    ))


def _show_random_split(metrics: pd.DataFrame) -> str:
    """Show how much a random split flatters the models.

    Args:
        metrics: Metrics table.

    Returns:
        One paragraph.
    """
    r2 = formatting.select(metrics, model=model_specs.LGBM_CLIMATE).set_index([
        "crop",
        "scheme",
    ])["r2"]
    number = formatting.format_number
    phrases = [
        f"{crop}, {number(r2[crop, schemes.RANDOM_SPLIT])} against "
        f"{number(r2[crop, schemes.FUTURE_YEARS])}"
        for crop in settings.CROPS
    ]
    return (
        "**How misleading the random split is.** R² of LightGBM with climate "
        "only when rows are mixed at random, against future years: "
        f"{'; '.join(phrases)}."
    )


def detail_other_data(results: results_lib.Results) -> str:
    """Detail question 2.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    everything = formatting.select(results["other_data"], subset=base.ALL)
    blocks = [
        (
            row["crop"],
            row["block"],
            row["model"],
            formatting.format_with_interval(row),
            formatting.interpret_change(row),
        )
        for _, row in everything.sort_values([
            "crop",
            "block",
            "model",
        ]).iterrows()
    ]
    federation = [
        (
            row["subset"],
            row["model"],
            row["block"],
            formatting.format_number(row["r2_without"]),
            formatting.format_number(row["r2_with"]),
            formatting.format_with_interval(row),
            formatting.interpret_change(row),
        )
        for _, row in results["federation_contribution"].iterrows()
    ]
    return "\n\n".join((
        "## 2. Other open data",
        "Change in R² in future years when each block is added, on its "
        f"own, to the history. There are {len(blocks)} comparisons: by "
        "chance, some may differ from zero.",
        formatting.build_markdown_table(
            ("Crop", "Block", "Model", "Change", "Reading"), blocks
        ),
        "**National coffee production.** It only uses the Federation's "
        "production of the year and the totals of the previous one, which "
        "are known before the EVA are published. It is evaluated since "
        "2014, the first year in which both sources agreed on the previous "
        "one. `rule` is repeating the previous year's yield.",
        formatting.build_markdown_table(
            (
                "Years",
                "Model",
                "Block",
                "R² without",
                "R² with",
                "Change",
                "Reading",
            ),
            federation,
        ),
        "Since 2013 the EVA total matches the Federation's almost exactly. "
        "Part of this improvement may reflect that the EVA are adjusted to "
        "that figure, and not a prediction of the harvest of each "
        "municipality.",
    ))


def detail_location(results: results_lib.Results) -> str:
    """Detail question 3.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    number = formatting.format_number
    table = results["location_validation"]
    rows = []
    for _, row in table[table["evaluated_on"] != relative_yield.OLD].iterrows():
        ranks = pd.notna(row["spearman"])
        rows.append((
            row["crop"],
            f"{row['trained_on']} → {row['evaluated_on']}",
            row["scheme"],
            row["model"],
            number(row["r2"]),
            formatting.format_rank(row) if ranks else "",
            number(row["low_tercile"]) if ranks else "",
            number(row["high_tercile"]) if ranks else "",
        ))
    correct = [
        f"{number(row['pct_high_correct'], 0)}% in {crop}"
        for crop, row in (
            (crop, results.find_neighbors(crop)) for crop in settings.CROPS
        )
    ]
    return "\n\n".join((
        "## 3. Location",
        "Yield relative to the national mean of each year, averaged by "
        f'municipality. "old" is {results.old_period} and "new", '
        f"{results.new_period}. The test that resembles choosing where to "
        "sow is old → new. The tercile columns give the real relative "
        "yield of the municipalities that the model placed in the lowest "
        "and in the highest third.",
        formatting.build_markdown_table(
            (
                "Crop",
                "Trained on → evaluated on",
                "Validation",
                "Model",
                "R²",
                "Spearman",
                "Low tercile",
                "High tercile",
            ),
            rows,
        ),
        "Of the municipalities marked as high by the neighbors, old → "
        f"new, these ended in the high tercile: {' and '.join(correct)}; "
        "by chance it would be 33%.",
        "The app shows a zone class only when the Spearman interval of "
        "that test is above zero. The original rule also required an R² "
        "above zero and was changed after seeing the results; the reason "
        "is in DECISIONS.md.",
    ))


def list_limits(results: results_lib.Results) -> str:
    """List what the results cannot support.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    years = results.last_year - results.first_year + 1
    test_years = results.last_year - settings.FIRST_TEST_YEAR + 1
    return "\n".join((
        "## Limits",
        "",
        "- Yields are reported municipal estimates, not measurements in plots.",
        "- The reporting system changed in 2019. A real change cannot be "
        "separated from one of method, which affects the old → new "
        "comparison.",
        "- Climate is that of the municipal seat. NASA POWER uses cells of "
        "about 50 km, which in the mountains mix very different "
        "elevations. That it adds nothing here does not mean that climate "
        "does not affect the crop.",
        f"- There are few years: {years} of yields and {test_years} for "
        "testing. Climate changes almost equally in the whole country, so "
        "the effective sample is small.",
        "- The harvest calendar only exists for recent years and was "
        "applied to all of them.",
        "- Yield says nothing about costs, quality, prices or access.",
    ))


def _find_outliers(outliers: pd.DataFrame) -> list[str]:
    """Find years with many municipalities far below the years around them.

    Args:
        outliers: Outliers table.

    Returns:
        One bullet for each crop and year.
    """
    return [
        f"- Whether the {crop} figures of {year} in {len(group)} "
        "municipalities are errors: their yield is a median of "
        f"{formatting.format_number(group['ratio'].median())} times the lower "
        "of the previous and next years. They were kept."
        for (crop, year), group in outliers.groupby(["crop", "year"])
        if len(group) >= _MIN_OUTLIERS
    ]


def list_unverified(results: results_lib.Results) -> str:
    """List what could not be checked.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    lines = [
        "## What could not be checked",
        "",
        "- Why values are repeated or adjusted: the sources do not document "
        "it.",
        *_find_outliers(results["outliers"]),
        "- Age and variety of the crops, which strongly affect yield: there "
        "are no open data by municipality and year.",
        "- Accuracy within a municipality: there are no data by plot.",
        "- FINAGRO credit starts in 2020, so its test uses very few years.",
    ]
    lines += [
        f"- {name} could not be downloaded; the analysis went on without it."
        for name in results.unavailable
    ]
    lines += [
        f"- {name} could not be updated; the previous copy was used."
        for name in results.stale
    ]
    return "\n".join(lines)
