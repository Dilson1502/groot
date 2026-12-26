"""Write which of two municipalities would yield more, in question 4."""

import pandas as pd

from src.config import settings
from src.services.experiments import comparisons
from src.services.publishing.report import formatting
from src.services.publishing.report import languages
from src.services.publishing.report import results as results_lib


def select_shown(results: results_lib.Results, name: str) -> pd.DataFrame:
    """Keep the years ahead that the app shows.

    Args:
        results: Delivered results.
        name: Table of the comparisons.

    Returns:
        Its rows.
    """
    horizons = results["horizon_validation"]
    keys = ["crop", "years_ahead"]
    return results[name].merge(horizons.loc[horizons["shown"], keys], on=keys)


def answer(
    results: results_lib.Results,
    language: languages.Language = languages.ENGLISH,
) -> str:
    """Tell how often the higher central value won in the next year.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        One or two sentences.
    """
    table = formatting.select(
        results["comparison_validation"],
        years_ahead=1,
        figures=comparisons.OWN_FIGURES,
    )
    parts = []
    for crop in settings.CROPS:
        row = formatting.select(table, crop=crop).iloc[0]
        parts.append(
            language.say(
                "{score} in {crop} (it can be used to name a favorite)"
                if row["favorite_supported"]
                else "{score} in {crop} (it cannot be used to name a favorite)",
                score=formatting.format_number(row["score"], 0, language),
                crop=language.name(crop),
            )
        )
    return language.say(
        "Between two municipalities, choosing the one with the higher central "
        "value for the next year scores, where guessing gives 50 and always "
        "being right gives 100: {parts}.",
        parts="; ".join(parts),
    )


def render(results: results_lib.Results) -> str:
    """Detail the comparison of municipalities.

    Args:
        results: Delivered results.

    Returns:
        Markdown text.
    """
    return "\n\n".join((
        "**Which of two municipalities would yield more.** Every two "
        "municipalities of the same tested year are compared. The favorite is "
        "the one with the higher central value: it scores 100 when it yields "
        "more, 50 when they tie and 0 otherwise, so guessing gives 50. "
        f'"{comparisons.OWN_FIGURES}" leaves out the pairs with a yield copied '
        "from the previous year or adjusted like the rest of the country. The "
        "simple rule chooses the one with the higher last known yield:",
        _list_scores(results),
        "A favorite is named when its score is provably above 50 in both "
        "counts and the simple rule is not provably better. The next table "
        "tests the limits. Lower risk: how much more often the municipality "
        "with the lower lower limit ended below the higher one of the two. "
        "Higher potential: how much more often the one with the higher upper "
        "limit ended above the lower one of the two. Both are in percentage "
        "points, and each is named when it is provably above zero in both "
        "counts:",
        _list_limits(results),
        f"Pairs by difference between their central values, with "
        f'"{comparisons.OWN_FIGURES}". The favorite is '
        f"{comparisons.CLEAR} from {comparisons.MIN_CLEAR_PCT}% of wins and "
        f"{comparisons.SLIGHT} from {comparisons.MIN_SLIGHT_PCT}%, if its "
        "score is provably above 50:",
        _list_odds(results),
        "The pairs share years and municipalities, so there is much less "
        "evidence than their number suggests. With few tested years the "
        "intervals are too narrow.",
    ))


def _list_scores(results: results_lib.Results) -> str:
    """List the points of the favorite.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    return formatting.build_markdown_table(
        (
            "Crop",
            "Years ahead",
            "Figures",
            "Tested years",
            "Pairs",
            "Score",
            "Simple rule",
            "Change",
            "Favorite named",
        ),
        [
            (
                row["crop"],
                row["years_ahead"],
                row["figures"],
                row["tested_years"],
                row["n_pairs"],
                formatting.format_with_interval(row, "score", "score_", 1),
                formatting.format_number(row["last_yield_score"], 1),
                formatting.format_with_interval(row, "change", "change_", 1),
                "yes" if row["favorite_supported"] else "no",
            )
            for _, row in select_shown(
                results, "comparison_validation"
            ).iterrows()
        ],
    )


def _list_limits(results: results_lib.Results) -> str:
    """List what the limits tell about risk and potential.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    return formatting.build_markdown_table(
        (
            "Crop",
            "Years ahead",
            "Figures",
            "Lower risk",
            "Named",
            "Higher potential",
            "Named",
        ),
        [
            (
                row["crop"],
                row["years_ahead"],
                row["figures"],
                formatting.format_with_interval(row, "floor", "floor_", 1),
                "yes" if row["floor_supported"] else "no",
                formatting.format_with_interval(row, "ceiling", "ceiling_", 1),
                "yes" if row["ceiling_supported"] else "no",
            )
            for _, row in select_shown(
                results, "comparison_validation"
            ).iterrows()
        ],
    )


def _list_odds(results: results_lib.Results) -> str:
    """List the wins by size of the difference.

    Args:
        results: Delivered results.

    Returns:
        Markdown table.
    """
    table = formatting.select(
        select_shown(results, "comparison_odds"),
        figures=comparisons.OWN_FIGURES,
    )
    return formatting.build_markdown_table(
        (
            "Crop",
            "Years ahead",
            "Difference",
            "Pairs",
            "% wins",
            "% ties",
            "Score",
            "Favorite",
        ),
        [
            (
                row["crop"],
                row["years_ahead"],
                f"from {row['min_gap_pct']}%",
                row["n_pairs"],
                formatting.format_number(row["win_pct"], 1),
                formatting.format_number(row["tie_pct"], 1),
                formatting.format_with_interval(row, "score", "score_", 1),
                row["verdict"],
            )
            for _, row in table[table["n_pairs"] > 0].iterrows()
        ],
    )
