"""Test the Spanish version of the research."""

import ast
import collections
from collections.abc import Iterator
import logging
import pathlib
import re
import string

import pandas as pd
import pytest

from src.clients import http
from src.clients.sources import catalog
from src.config import settings
from src.io.readers import result_tables
from src.services.publishing.report import languages
from src.services.publishing.report import research
from src.services.publishing.report import results as results_lib
from src.services.publishing.report import sections
from src.services.publishing.report import spanish
from src.services.publishing.report import training

_RESULTS = settings.find_paths().results
_REPORT = pathlib.Path(languages.__file__).parent


def _list_options(node: ast.expr) -> Iterator[str]:
    """List the texts that an argument can have, whatever its branch.

    Args:
        node: Argument of a call.

    Yields:
        Each text.
    """
    if isinstance(node, ast.IfExp):
        yield from _list_options(node.body)
        yield from _list_options(node.orelse)
    else:
        # Refuse other expressions: their texts would escape this check.
        assert isinstance(node, ast.Constant), ast.unparse(node)
        yield str(node.value)


def _find_said(tree: ast.AST) -> set[str]:
    """Find the texts that the code gives to `Language.say`.

    Args:
        tree: Parsed module.

    Returns:
        Every text, whatever its branch.
    """
    return {
        text
        for call in ast.walk(tree)
        if isinstance(call, ast.Call)
        and isinstance(call.func, ast.Attribute)
        and call.func.attr == "say"
        for text in _list_options(call.args[0])
    }


def _count_fields(text: str) -> collections.Counter[str]:
    """Count the values that a text names in braces.

    Args:
        text: Text with fields.

    Returns:
        Times that each name appears.
    """
    parts = string.Formatter().parse(text)
    return collections.Counter(name for _, name, _, _ in parts if name)


def _split(language: languages.Language) -> list[str]:
    """Split a version of the research by its titles.

    Args:
        language: Language of the version.

    Returns:
        Text of each part, in order.
    """
    text = language.template.read_text(encoding="utf-8")
    return re.split(r"^##+ ", text, flags=re.MULTILINE)


def test_every_text_of_the_code_has_a_spanish_version() -> None:
    texts: set[str] = set()
    for file in _REPORT.glob("*.py"):
        texts |= _find_said(ast.parse(file.read_text(encoding="utf-8")))
    assert texts == set(spanish.TEXTS)


@pytest.mark.parametrize("text", spanish.TEXTS)
def test_a_spanish_text_gives_the_same_values(text: str) -> None:
    assert _count_fields(spanish.TEXTS[text]) == _count_fields(text)


def test_each_part_gives_the_same_values_in_both_versions() -> None:
    english, translated = map(_split, (languages.ENGLISH, languages.SPANISH))
    assert len(english) == len(translated)
    for one, other in zip(english, translated, strict=True):
        assert _count_fields(one) == _count_fields(other), one.splitlines()[0]


def test_every_name_of_the_tables_has_a_spanish_version() -> None:
    names = set(settings.CROPS) | set(sections.REASONS.values())
    for table, column in (
        ("other_data", "block"),
        ("location_validation", "model"),
        ("metrics", "scheme"),
        ("metrics", "model"),
    ):
        names |= set(pd.read_csv(_RESULTS / f"{table}.csv")[column])
    # Leave out the simple rules and the neighbors, which are never named.
    names = {
        name for name in names if not name.startswith(("baseline", "neighbors"))
    }
    assert names <= set(spanish.NAMES)


def test_every_source_has_a_spanish_name(tmp_path: pathlib.Path) -> None:
    sources = catalog.list_sources(tmp_path, http.HttpClient())
    assert {source.name for source in sources} <= set(spanish.NAMES)


def test_numbers_use_the_marks_of_colombia() -> None:
    assert languages.SPANISH.format_figure("21,279.5") == "21.279,5"
    assert languages.ENGLISH.format_figure("21,279.5") == "21,279.5"


def test_a_missing_text_stays_in_english_and_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    language = languages.Spanish(texts={}, names={})
    with caplog.at_level(logging.WARNING):
        assert language.say("{n} rows", n=3) == "3 rows"
    assert "{n} rows" in caplog.text


def test_the_spanish_research_leaves_nothing_in_english(
    caplog: pytest.LogCaptureFixture,
) -> None:
    results = results_lib.Results(result_tables.read_all(_RESULTS), (), ())
    samples = training.read_samples(_RESULTS)
    with caplog.at_level(logging.WARNING):
        text = research.render(results, samples, languages.SPANISH)
    assert not caplog.messages
    assert "nan" not in text.split()
