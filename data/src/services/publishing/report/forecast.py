"""Question 4 of the report: can the next years be forecast?"""

from src.config import settings
from src.modeling.evaluation import ranges
from src.services.experiments import base
from src.services.experiments import forecast
from src.services.experiments import horizons
from src.services.publishing import forecast_rows
from src.services.publishing.report import comparison
from src.services.publishing.report import formatting
from src.services.publishing.report import results as results_lib


def answer(results: results_lib.Results) -> str:
    """Answers whether the next years can be forecast.

    Args:
        results: Delivered results.

    Returns:
        One paragraph, without its title.
    """
    phrases = []
    for crop in settings.CROPS:
        test = forecast_rows.find_test(dict(results.tables), crop)
        everything, worst = test.everything, test.worst
        better = formatting.reading(everything) == "improves"
        phrases.append(
            f"In {crop}, it contained "
            f"{formatting.number(everything['coverage_pct'], 0)}% of the "
            f"yields, and {formatting.number(worst['coverage_pct'], 0)}% in "
            f"the worst year ({int(worst['year'])}); the central value "
            f"{'improves' if better else 'does not provably improve'} on "
            "repeating the previous year (change in R² "
            f"{formatting.with_interval(everything)})."
        )
    return (
        "Only as a range. Test: predict each year with the earlier ones and "
        f"give a range that should contain {ranges.NOMINAL_PCT}% of the "
        "yields. "
        + " ".join(phrases)
        + f" {reach(results)} {comparison.answer(results)}"
    )


def reach(results: results_lib.Results) -> str:
    """Tells how many years ahead the forecast of each crop goes.

    Args:
        results: Delivered results.

    Returns:
        A sentence.
    """
    table = results["horizon_validation"]
    shown = table[table["shown"]]
    parts = []
    for crop in settings.CROPS:
        own = shown[shown["crop"] == crop]
        low, high = (
            formatting.number(value, 0)
            for value in (own["coverage_pct"].min(), own["coverage_pct"].max())
        )
        parts.append(f"{len(own)} in {crop} (between {low}% and {high}%)")
    return (
        "The years ahead that can be shown, with the share of yields that "
        f"their ranges contained: {'; '.join(parts)}."
    )


def render(results: results_lib.Results) -> str:
    """Details question 4.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    return "\n\n".join((
        "## 4. Forecast of the next years",
        "LightGBM is trained for five quantiles of the yield with the history "
        "of the municipalities, and its limits are moved by the errors of "
        "earlier test years. It was chosen among three methods by its pinball "
        "loss, which grows when a range is wrong or too wide; choosing with "
        "the same years makes it look slightly better than it is. The wide "
        f"range should contain {ranges.NOMINAL_PCT}% of the yields and the "
        f"narrow one, {ranges.INNER_NOMINAL_PCT}%:",
        _comparison(results),
        f"Test of the chosen method ({forecast.CHOSEN}). R² and MAE without "
        "the model are those of repeating the previous year:",
        _validation(results),
        "Percentage of yields inside, below and above the wide range. A whole "
        "year can go wrong at once, because many municipalities change "
        "together:",
        _by_year(results),
        _first_rule(results),
        "The same method, with its own models for each number of years ahead "
        "and only with what was known when each forecast was made. The ranges "
        "keep their share because they widen. A simple range uses the last "
        "yield of the municipality with its earlier errors, or the yields of "
        "the whole country:",
        horizons_table(results),
        "A year is shown when it has at least "
        f"{horizons.MIN_TESTED_YEARS} tested years, its range contained at "
        f"least {horizons.MIN_COVERAGE_PCT}% of the yields, its pinball loss "
        "is lower than that of both simple ranges and the years before it are "
        "shown too. The next year is always shown, as explained above.",
        comparison.render(results),
    ))


def horizons_table(results: results_lib.Results) -> str:
    """Lists the test of each number of years ahead.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    return formatting.markdown_table(
        (
            "Crop",
            "Years ahead",
            "Tested years",
            "% in wide range",
            "Worst year",
            "Mean width, t/ha",
            "Pinball loss",
            "Loss, last yield",
            "Loss, country",
            "Meets the rule",
            "Shown",
        ),
        [
            (
                row["crop"],
                row["years_ahead"],
                row["tested_years"],
                formatting.number(row["coverage_pct"], 0),
                f"{formatting.number(row['worst_coverage_pct'], 0)} "
                f"({row['worst_year']})",
                formatting.number(row["mean_width"]),
                formatting.number(row["pinball_loss"], 4),
                formatting.number(row["pinball_last_yield"], 4),
                formatting.number(row["pinball_national"], 4),
                "yes" if row["meets_rule"] else "no",
                "yes" if row["shown"] else "no",
            )
            for _, row in results["horizon_validation"].iterrows()
        ],
    )


def _comparison(results: results_lib.Results) -> str:
    """Compares the methods.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    return formatting.markdown_table(
        (
            "Crop",
            "Method",
            "Years",
            "Pinball loss",
            "% in wide range",
            "% in narrow range",
            "Mean width, t/ha",
        ),
        [
            (
                row["crop"],
                row["method"],
                row["subset"],
                formatting.number(row["pinball_loss"], 4),
                formatting.number(row["coverage_pct"], 0),
                formatting.number(row["inner_coverage_pct"], 0),
                formatting.number(row["mean_width"]),
            )
            for _, row in results["forecast_comparison"].iterrows()
        ],
    )


def _validation(results: results_lib.Results) -> str:
    """Compares the central value with repeating the previous year.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    return formatting.markdown_table(
        (
            "Crop",
            "Years",
            "n",
            "% in wide range",
            "R² without",
            "R² with",
            "Change",
            "Reading",
            "MAE without",
            "MAE with",
        ),
        [
            (
                row["crop"],
                row["subset"],
                row["n"],
                formatting.number(row["coverage_pct"], 0),
                formatting.number(row["r2_without"]),
                formatting.number(row["r2_with"]),
                formatting.with_interval(row),
                formatting.reading(row),
                formatting.number(row["mae_without"], 3),
                formatting.number(row["mae_with"], 3),
            )
            for _, row in results["forecast_validation"].iterrows()
        ],
    )


def _by_year(results: results_lib.Results) -> str:
    """Lists the coverage of each year.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    return formatting.markdown_table(
        ("Crop", "Year", "% in range", "% below", "% above"),
        [
            (
                row["crop"],
                row["year"],
                *(
                    formatting.number(row[f"{name}_pct"], 0)
                    for name in ("coverage", "below", "above")
                ),
            )
            for _, row in results["forecast_by_year"].iterrows()
        ],
    )


def _first_rule(results: results_lib.Results) -> str:
    """Tells whether the rule that was set first would show the forecast.

    Args:
        results: Delivered results.

    Returns:
        One paragraph.
    """
    tables = dict(results.tables)
    verdicts = [
        f"{crop}, "
        + (
            "yes"
            if forecast_rows.find_test(tables, crop).meets_first_rule
            else "no"
        )
        for crop in settings.CROPS
    ]
    return (
        "The rule that was set before the first test only showed the forecast "
        "of a crop when the wide range contained at least "
        f"{forecast_rows.MIN_COVERAGE_PCT}% of the yields, in "
        f"{base.ALL} the years and in the recent ones, and the central value "
        "provably improved on repeating the previous year. Would it be met "
        f"now? {'; '.join(verdicts).capitalize()}. The app shows the forecast "
        "anyway, with these figures next to it; the reason is in DECISIONS.md."
    )
