"""Counts the rows and the models of each experiment, for the research."""

import pathlib

import pandas as pd

from src.config import settings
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
# Each comparison trains the model without the block and with it.
_PAIR = 2


def read_samples(folder: pathlib.Path) -> pd.DataFrame:
    """Reads which rows the models use.

    Args:
        folder: Folder with the result tables.

    Returns:
        Crop, code and year of every row, once.
    """
    # The random split tests every row, and each model repeats them.
    return result_tables.read_predicted_rows(
        folder, schemes.RANDOM_SPLIT, model_specs.PREVIOUS_YEAR
    )


def render(
    results: results_lib.Results,
    samples: pd.DataFrame,
    language: languages.Language,
) -> dict[str, str]:
    """Describes the rows and the number of trained models.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Texts by name.
    """
    fits = _fits(results, samples)
    crops = [language.name(crop).capitalize() for crop in settings.CROPS]
    return {
        "samples_table": _samples_table(samples, language),
        "years_table": _years_table(samples, language),
        "schemes_table": _schemes_table(results, samples, language),
        "horizon_years_table": _horizons_table(results, language),
        "fits_table": formatting.markdown_table(
            (language.name("Experiment"), *crops, language.name("Total")),
            [
                (
                    language.name(name),
                    *(
                        formatting.count(n, language)
                        for n in (*counts, sum(counts))
                    ),
                )
                for name, counts in fits.items()
            ],
        ),
        "total_fits": formatting.count(sum(map(sum, fits.values())), language),
        "placebo_repetitions": str(results["placebo"]["seed"].nunique()),
        "retrained_years": adjusted_years(results, language),
    }


def adjusted_years(
    results: results_lib.Results, language: languages.Language
) -> str:
    """Lists the years with a uniform adjustment.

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
        for crop, years in _adjusted_years(results).items()
    )


def _own(samples: pd.DataFrame, crop: str) -> pd.DataFrame:
    """Keeps the rows of a crop.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Its rows.
    """
    return formatting.select(samples, crop=crop)


def _test_years(samples: pd.DataFrame, crop: str) -> list[int]:
    """Lists the years that are predicted with the ones before them.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        The years, in order.
    """
    years = _own(samples, crop)["year"].unique()
    return sorted(int(y) for y in years if y >= settings.FIRST_TEST_YEAR)


def _departments(samples: pd.DataFrame, crop: str) -> int:
    """Counts the departments with rows.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of departments.
    """
    return int(_own(samples, crop)["code"].str[:2].nunique())


def _adjusted_years(results: results_lib.Results) -> dict[str, list[int]]:
    """Lists the years with a uniform adjustment.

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


def _samples_table(samples: pd.DataFrame, language: languages.Language) -> str:
    """Describes the rows of each crop.

    Args:
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    rows = []
    for crop in settings.CROPS:
        own = _own(samples, crop)
        rows.append((
            language.name(crop),
            formatting.count(len(own), language),
            own["code"].nunique(),
            _departments(samples, crop),
            f"{own['year'].min()}-{own['year'].max()}",
        ))
    return formatting.markdown_table(
        map(
            language.name,
            ("Crop", "Rows", "Municipalities", "Departments", "Years"),
        ),
        rows,
    )


def _years_table(samples: pd.DataFrame, language: languages.Language) -> str:
    """Lists the training and test rows of each tested year.

    Args:
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    years = [_own(samples, crop)["year"] for crop in settings.CROPS]
    first = samples["year"].min()
    headers = [language.name("Tested year"), language.name("Trains with")]
    for crop in map(language.name, settings.CROPS):
        headers += [
            language.say("Training rows, {crop}", crop=crop),
            language.say("Tested rows, {crop}", crop=crop),
        ]
    rows = []
    for test in _test_years(samples, settings.COFFEE):
        counts = [
            formatting.count(n, language)
            for own in years
            for n in ((own < test).sum(), (own == test).sum())
        ]
        rows.append((test, f"{first}-{test - 1}", *counts))
    return formatting.markdown_table(headers, rows)


def _splits(samples: pd.DataFrame, crop: str) -> dict[str, int]:
    """Counts how many times each scheme splits the rows.

    Args:
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of splits, by scheme.
    """
    departments = _departments(samples, crop)
    return {
        schemes.FUTURE_YEARS: len(_test_years(samples, crop)),
        schemes.UNSEEN_MUNICIPALITY_WITH_HISTORY: _PARTS,
        schemes.UNSEEN_MUNICIPALITY_NO_HISTORY: _PARTS,
        schemes.UNSEEN_DEPARTMENT_WITH_HISTORY: departments,
        schemes.UNSEEN_DEPARTMENT_NO_HISTORY: departments,
        schemes.RANDOM_SPLIT: _PARTS,
    }


def _trained(results: results_lib.Results, scheme: str) -> list[str]:
    """Lists the models that learn something in a scheme.

    Args:
        results: Delivered results.
        scheme: Scheme.

    Returns:
        Names of the models, without the simple rules.
    """
    names = formatting.select(results["metrics"], scheme=scheme)["model"]
    return [n for n in names.unique() if not n.startswith(_BASELINE)]


def _schemes_table(
    results: results_lib.Results,
    samples: pd.DataFrame,
    language: languages.Language,
) -> str:
    """Lists the splits and the models of each scheme.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    splits = {crop: _splits(samples, crop) for crop in settings.CROPS}
    return formatting.markdown_table(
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
                "; ".join(map(language.name, _trained(results, scheme))),
            )
            for scheme in splits[settings.COFFEE]
        ],
    )


def _horizons_table(
    results: results_lib.Results, language: languages.Language
) -> str:
    """Lists the tested years of each number of years ahead.

    Args:
        results: Delivered results.
        language: Language of the text.

    Returns:
        Markdown table.
    """
    table = formatting.select(
        results["horizon_validation"], crop=settings.COFFEE
    )
    return formatting.markdown_table(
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


def _fits(
    results: results_lib.Results, samples: pd.DataFrame
) -> dict[str, list[int]]:
    """Counts the trained models of each experiment.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.

    Returns:
        Number of models of each crop, by experiment.
    """
    by_crop = [_crop_fits(results, samples, crop) for crop in settings.CROPS]
    return {name: [fits[name] for fits in by_crop] for name in by_crop[0]}


def _crop_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> dict[str, int]:
    """Counts the trained models of a crop.

    Args:
        results: Delivered results.
        samples: Result of `read_samples`.
        crop: Crop.

    Returns:
        Number of models, by experiment.
    """
    n_years = len(_test_years(samples, crop))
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
            splits * len(_trained(results, scheme))
            for scheme, splits in _splits(samples, crop).items()
        ),
        "Climate, retrained without doubtful years": _retrained_fits(
            results, samples, crop
        ),
        "Variants of the hyperparameters": n_years
        * _PAIR
        * len(own["hyperparameter_sensitivity"]),
        "Placebo": n_years * len(own["placebo"]),
        # Each type of model is also trained with the history alone.
        "Other open data": n_years * (len(blocks) + blocks["model"].nunique()),
        "National production": _federation_fits(results, samples, crop),
        "Location": _location_fits(results, samples, crop),
        "Forecast of the next year, three methods": n_years
        * (1 + len(quantiles.QUANTILES)),
        "Forecast of several years": _horizon_fits(
            results, own["horizon_validation"]
        ),
    }


def _retrained_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> int:
    """Counts the models trained again without the doubtful years.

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
        left_out = _adjusted_years(results)[crop] if adjusted else [first_new]
        years = set(_test_years(samples, crop)) - set(left_out)
        total += _PAIR * len(years)
    return total


def _federation_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> int:
    """Counts the models with the national production, only for coffee.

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
    # Its first test year is one later: it needs a change of the national total.
    years = len(_test_years(samples, crop)) - 1
    return years * (len(table) + table["model"].nunique())


def _location_fits(
    results: results_lib.Results, samples: pd.DataFrame, crop: str
) -> int:
    """Estimates the models trained to predict unseen places.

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
    parts = _LOCATION_PARTS + _departments(samples, crop)
    return _LOCATION_COMBINATIONS * len(trained) * parts


def _horizon_fits(results: results_lib.Results, table: pd.DataFrame) -> int:
    """Counts the models that forecast several years ahead.

    Args:
        results: Delivered results.
        table: Validation of each number of years ahead of a crop.

    Returns:
        Number of models, with the ones of the published forecasts.
    """
    first = settings.FIRST_TEST_YEAR + table["years_ahead"] - 1
    tests = int((results.last_year - first + 1).sum())
    return (tests + int(table["shown"].sum())) * len(quantiles.QUANTILES)
