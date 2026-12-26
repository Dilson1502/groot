"""Write the results and the research, with the figures of the tables."""

from collections.abc import Mapping
import json
import pathlib

import pandas as pd

from src.config import settings
from src.io import raw_files
from src.services.publishing.report import answers
from src.services.publishing.report import forecast
from src.services.publishing.report import languages
from src.services.publishing.report import research
from src.services.publishing.report import results as results_lib
from src.services.publishing.report import sections
from src.services.publishing.report import training

_SECTIONS = (
    answers.render,
    sections.describe_data_quality,
    sections.detail_climate,
    sections.detail_other_data,
    sections.detail_location,
    forecast.render,
    sections.list_limits,
    sections.list_unverified,
)


def list_outputs(paths: settings.Paths) -> tuple[pathlib.Path, ...]:
    """List the documents.

    Args:
        paths: Project folders.

    Returns:
        The report of the results, and the research in English and in Spanish.
    """
    spanish = paths.research.with_suffix(".es.md")
    return paths.report, paths.research, spanish


def render(
    paths: settings.Paths, tables: Mapping[str, pd.DataFrame]
) -> tuple[str, ...]:
    """Build the documents, with the sources that failed to download.

    Args:
        paths: Project folders.
        tables: Delivered tables, by name.

    Returns:
        Markdown text of each one of `list_outputs`.
    """
    unavailable, stale = (
        tuple(json.loads((paths.raw / name).read_text(encoding="utf-8")))
        for name in (raw_files.UNAVAILABLE_SOURCES, raw_files.STALE_FILES)
    )
    results = results_lib.Results(tables, unavailable, stale)
    report = "\n\n".join(section(results) for section in _SECTIONS) + "\n"
    samples = training.read_samples(paths.results)
    return (
        report,
        research.render(results, samples, languages.ENGLISH),
        research.render(results, samples, languages.SPANISH),
    )


def write(paths: settings.Paths, tables: Mapping[str, pd.DataFrame]) -> None:
    """Write the documents.

    Args:
        paths: Project folders.
        tables: Delivered tables, by name.
    """
    for path, text in zip(
        list_outputs(paths), render(paths, tables), strict=True
    ):
        path.write_text(text, encoding="utf-8", newline="\n")
