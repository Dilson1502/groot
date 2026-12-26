"""Writes RESULTS.md. Every figure and conclusion comes from the tables."""

from collections.abc import Mapping
import json

import pandas as pd

from src.config import settings
from src.io import raw_files
from src.services.publishing.report import answers
from src.services.publishing.report import forecast
from src.services.publishing.report import results as results_lib
from src.services.publishing.report import sections

_SECTIONS = (
    answers.render,
    sections.data_quality,
    sections.climate,
    sections.other_data,
    sections.location,
    forecast.render,
    sections.limits,
    sections.unverified,
)


def render(paths: settings.Paths, tables: Mapping[str, pd.DataFrame]) -> str:
    """Builds the report, with the sources that failed in the last download.

    Args:
        paths: Project folders.
        tables: Delivered tables, by name.

    Returns:
        Markdown text.
    """
    unavailable, stale = (
        tuple(json.loads((paths.raw / name).read_text(encoding="utf-8")))
        for name in (raw_files.UNAVAILABLE_SOURCES, raw_files.STALE_FILES)
    )
    results = results_lib.Results(tables, unavailable, stale)
    return "\n\n".join(section(results) for section in _SECTIONS) + "\n"


def write(paths: settings.Paths, tables: Mapping[str, pd.DataFrame]) -> None:
    """Writes the report.

    Args:
        paths: Project folders.
        tables: Delivered tables, by name.
    """
    paths.report.write_text(
        render(paths, tables), encoding="utf-8", newline="\n"
    )
