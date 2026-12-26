"""Count the rows and the models of each experiment, for the research."""

import pathlib

import pandas as pd

from src.config import settings
from src.config import units
from src.io.readers import result_tables
from src.modeling.evaluation import schemes
from src.modeling.models import quantiles
from src.services.experiments import base
from src.services.experiments import location
from src.services.experiments import model_specs
from src.services.experiments import other_data
from src.services.publishing.report import formatting
from src.services.publishing.report import languages
from src.services.publishing.report import results as results_lib

_PARTS = 5
_LOCATION_PARTS = 10
_LOCATION_COMBINATIONS = 4
_BASELINE = "baseline"
# Count two models per comparison: without the block and with it.
_PAIR = 2


def read_samples(folder: pathlib.Path) -> pd.DataFrame:
    """Read which rows the models use.

    Args:
        folder: Folder with the result tables.

    Returns:
        Crop, code and year of every row, once.
    """
    # Read a single model: the random split tests every row with each one.
    return result_tables.read_predicted_rows(
        folder, schemes.RANDOM_SPLIT, model_specs.PREVIOUS_YEAR
    )


def render(
    results: results_lib.Results,
    samples: pd.DataFrame,
    language: languages.Language,
) -> dict[str, str]:
    """Describe the rows and the number of trained models.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    fits = _count_fits(results, samples)
    crops = [language.name(crop).capitalize() for crop in settings.CROPS]
    return {
        "samples_table": _build_samples_table(samples, language),
        "years_table": _build_years_table(samples, language),
        "schemes_table": _build_schemes_table(results, samples, language),
        "horizon_years_table": _build_horizons_table(results, language),
        "fits_table": formatting.build_markdown_table(
            (language.name("Experiment"), *crops, language.name("Total")),
            [
                (
                    language.name(name),
                    *(
                        formatting.format_count(n, language)
                        for n in (*counts, sum(counts))
                    ),
                )
                for name, counts in fits.items()
            ],
        ),
        "total_fits": formatting.format_count(
            sum(map(sum, fits.values())), language
        ),
        "placebo_repetitions": str(results["placebo"]["seed"].nunique()),
        "retrained_years": list_adjusted_years(results, language),
    }


def list_adjusted_years(
    results: results_lib.Results, language: languages.Language
) -> str:
    """List the years with a uniform adjustment.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        The years of each crop.
    """
    return "; ".join(
        language.say(
            "in {crop}, {items}",
            crop=language.name(crop),
            items=", ".join(map(str, years)) or language.say("none"),
        )
        for crop, years in _find_adjusted_years(results).items()
    )


def _select_crop(samples: pd.DataFrame, crop: str) -> pd.DataFrame:
    """Keep the rows of a crop.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Its rows.
    """
    return formatting.select(samples, crop=crop)


def _list_test_years(samples: pd.DataFrame, crop: str) -> list[int]:
    """List the years that are predicted with the ones before them.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        The years, in order.
    """
    years = _select_crop(samples, crop)["year"].unique()
    return sorted(int(y) for y in years if y >= settings.FIRST_TEST_YEAR)


def _count_departments(samples: pd.DataFrame, crop: str) -> int:
    """Count the departments with rows.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of departments.
    """
    return int(
        _select_crop(samples, crop)["code"]
        .str[: units.DEPARTMENT_DIGITS]
        .nunique()
    )


def _find_adjusted_years(results: results_lib.Results) -> dict[str, list[int]]:
    """List the years with a uniform adjustment.

    Args:
        results: Delivered results.

    Returns:
        Years by crop.
    """
    audit = results["audit_by_year"]
    adjusted = audit[audit["uniform_adjustment"]]
    return {
        crop: formatting.select(adjusted, crop=crop)["year"].tolist()
        for crop in settings.CROPS
    }


def _build_samples_table(
    samples: pd.DataFrame, language: languages.Language
) -> str:
    """Describe the rows of each crop.

    Args:
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    rows = []
    for crop in settings.CROPS:
        own = _select_crop(samples, crop)
        rows.append((
            language.name(crop),
            formatting.format_count(len(own), language),
            own["code"].nunique(),
            _count_departments(samples, crop),
            f"{own['year'].min()}-{own['year'].max()}",
        ))
    return formatting.build_markdown_table(
        map(
            language.name,
            ("Crop", "Rows", "Municipalities", "Departments", "Years"),
        ),
        rows,
    )


def _build_years_table(
    samples: pd.DataFrame, language: languages.Language
) -> str:
    """List the training and test rows of each tested year.

    Args:
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    years = [_select_crop(samples, crop)["year"] for crop in settings.CROPS]
    first = samples["year"].min()
    headers = [language.name("Tested year"), language.name("Trains with")]
    for crop in map(language.name, settings.CROPS):
        headers += [
            language.say("Training rows, {crop}", crop=crop),
            language.say("Tested rows, {crop}", crop=crop),
        ]
    rows = []
    for test in _list_test_years(samples, settings.COFFEE):
        counts = [
            formatting.format_count(n, language)
            for own in years
            for n in ((own < test).sum(), (own == test).sum())
        ]
        rows.append((test, f"{first}-{test - 1}", *counts))
    return formatting.build_markdown_table(headers, rows)


def _count_splits(samples: pd.DataFrame, crop: str) -> dict[str, int]:
    """Count how many times each scheme splits the rows.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of splits, by scheme.
    """
    departments = _count_departments(samples, crop)
    return {
        schemes.FUTURE_YEARS: len(_list_test_years(samples, crop)),
        schemes.UNSEEN_MUNICIPALITY_WITH_HISTORY: _PARTS,
        schemes.UNSEEN_MUNICIPALITY_NO_HISTORY: _PARTS,
        schemes.UNSEEN_DEPARTMENT_WITH_HISTORY: departments,
        schemes.UNSEEN_DEPARTMENT_NO_HISTORY: departments,
        schemes.RANDOM_SPLIT: _PARTS,
    }


def _list_trained(results: results_lib.Results, scheme: str) -> list[str]:
    """List the models that learn something in a scheme.

    Args:
        results: Delivered results.
        scheme: Scheme.

    Returns:
        Names of the models, without the simple rules.
    """
    names = formatting.select(results["metrics"], scheme=scheme)["model"]
    return [n for n in names.unique() if not n.startswith(_BASELINE)]


def _build_schemes_table(
    results: results_lib.Results,
    samples: pd.DataFrame,
    language: languages.Language,
) -> str:
    """List the splits and the models of each scheme.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    splits = {crop: _count_splits(samples, crop) for crop in settings.CROPS}
    return formatting.build_markdown_table(
        (
            language.name("Test"),
            *(
                language.say("Splits, {crop}", crop=language.name(crop))
                for crop in settings.CROPS
            ),
            language.name("Trained models"),
        ),
        [
            (
                language.name(scheme),
                *(splits[crop][scheme] for crop in settings.CROPS),
                "; ".join(map(language.name, _list_trained(results, scheme))),
            )
            for scheme in splits[settings.COFFEE]
        ],
    )


def _build_horizons_table(
    results: results_lib.Results, language: languages.Language
) -> str:
    """List the tested years of each number of years ahead.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    table = formatting.select(
        results["horizon_validation"], crop=settings.COFFEE
    )
    return formatting.build_markdown_table(
        map(
            language.name,
            (
                "Years ahead",
                "To forecast a year, trains with yields until",
                "Forecast years",
                "Years with a tested range",
            ),
        ),
        [
            (
                row["years_ahead"],
                language.say(
                    "{n} year before"
                    if row["years_ahead"] == 1
                    else "{n} years before",
                    n=row["years_ahead"],
                ),
                f"{settings.FIRST_TEST_YEAR + row['years_ahead'] - 1}-"
                f"{results.last_year}",
                f"{row['first_test_year']}-{results.last_year}",
            )
            for _, row in table.iterrows()
        ],
    )


def _count_fits(
    results: results_lib.Results, samples: pd.DataFrame
) -> dict[str, list[int]]:
    """Count the trained models of each experiment.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.

    Returns:
        Number of models of each crop, by experiment.
    """
    by_crop = [
        _count_crop_fits(results, samples, crop) for crop in settings.CROPS
    ]
    return {name: [fits[name] for fits in by_crop] for name in by_crop[0]}


def _count_crop_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> dict[str, int]:
    """Count the trained models of a crop.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of models, by experiment.
    """
    n_years = len(_list_test_years(samples, crop))
    own = {
        name: formatting.select(results[name], crop=crop)
        for name in (
            "hyperparameter_sensitivity",
            "placebo",
            "other_data",
            "horizon_validation",
        )
    }
    blocks = formatting.select(own["other_data"], subset=base.ALL)
    return {
        "Climate, in the six tests": sum(
            splits * len(_list_trained(results, scheme))
            for scheme, splits in _count_splits(samples, crop).items()
        ),
        "Climate, retrained without doubtful years": _count_retrained_fits(
            results, samples, crop
        ),
        "Variants of the hyperparameters": n_years
        * _PAIR
        * len(own["hyperparameter_sensitivity"]),
        "Placebo": n_years * len(own["placebo"]),
        # Add the model with the history alone, for each type of model.
        "Other open data": n_years * (len(blocks) + blocks["model"].nunique()),
        "National production": _count_federation_fits(results, samples, crop),
        "Location": _estimate_location_fits(results, samples, crop),
        "Forecast of the next year, three methods": n_years
        * (1 + len(quantiles.QUANTILES)),
        "Forecast of several years": _count_horizon_fits(
            results, own["horizon_validation"]
        ),
    }


def _count_retrained_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> int:
    """Count the models trained again without the doubtful years.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of models.
    """
    table = formatting.select(results["climate_contribution"], crop=crop)
    first_new = settings.LAST_YEAR_OLD_SERIES + 1
    total = 0
    for subset in table["subset"]:
        if not subset.endswith(base.RETRAINED):
            continue
        adjusted = subset.startswith(base.WITHOUT_ADJUSTED_YEARS)
        left_out = (
            _find_adjusted_years(results)[crop] if adjusted else [first_new]
        )
        years = set(_list_test_years(samples, crop)) - set(left_out)
        total += _PAIR * len(years)
    return total


def _count_federation_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> int:
    """Count the models with the national production, only for coffee.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of models.
    """
    if crop != settings.COFFEE:
        return 0
    table = results["federation_contribution"]
    table = table[
        (table["model"] != other_data.RULE)
        & table["subset"].str.startswith(base.ALL)
    ]
    # Skip the first test year: it has no change of the national total.
    years = len(_list_test_years(samples, crop)) - 1
    return years * (len(table) + table["model"].nunique())


def _estimate_location_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> int:
    """Estimate the models trained to predict unseen places.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of models, with the departments of the other tests.
    """
    names = formatting.select(
        results["location_validation"], scheme=location.HELD_OUT_MUNICIPALITY
    )["model"].unique()
    trained = [
        n
        for n in names
        if not n.startswith(_BASELINE) and n != location.NEAREST
    ]
    parts = _LOCATION_PARTS + _count_departments(samples, crop)
    return _LOCATION_COMBINATIONS * len(trained) * parts


def _count_horizon_fits(
    results: results_lib.Results, table: pd.DataFrame
) -> int:
    """Count the models that forecast several years ahead.

    Args:
        results: Delivered results.
        table: Validation of each number of years ahead of a crop.

    Returns:
        Number of models, with the ones of the published forecasts.
    """
    first = settings.FIRST_TEST_YEAR + table["years_ahead"] - 1
    tests = int((results.last_year - first + 1).sum())
    return (tests + int(table["shown"].sum())) * len(quantiles.QUANTILES)
