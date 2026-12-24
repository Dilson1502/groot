"""Writes RESULTADOS.md. Every figure and conclusion comes from the published tables.

The report is a deliverable for Spanish-speaking readers, so its text is in Spanish.
"""

import json

import pandas as pd

from src.config import settings
from src.io import raw_files
from src.services.publishing.report import answers
from src.services.publishing.report import results as results_lib
from src.services.publishing.report import sections

_SECTIONS = (
    answers.render, sections.data_quality, sections.climate, sections.other_data,
    sections.location, sections.limits, sections.unverified)


def render(paths: settings.Paths, tables: dict[str, pd.DataFrame]) -> str:
    """Text of the report, with the sources that failed in the last download."""
    unavailable, stale = (
        tuple(json.loads((paths.raw / name).read_text(encoding="utf-8")))
        for name in (raw_files.UNAVAILABLE_SOURCES, raw_files.STALE_FILES))
    results = results_lib.Results(tables, unavailable, stale)
    return "\n\n".join(section(results) for section in _SECTIONS) + "\n"


def write(paths: settings.Paths, tables: dict[str, pd.DataFrame]) -> None:
    paths.report.write_text(render(paths, tables), encoding="utf-8", newline="\n")
