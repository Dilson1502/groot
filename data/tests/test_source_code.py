"""Test that a fingerprint changes with everything that can affect it."""

import pathlib

import pytest

from src.io.readers import source_code
from src.services.pipeline import pipeline
from src.services.pipeline.steps import experiment
from src.services.pipeline.steps import load
from src.services.pipeline.steps import prepare
from src.services.pipeline.steps import report

_FILES = {
    "__init__.py": "",
    "used.py": "from pkg.deep import base\nVALUE = 1\n",
    "unused.py": "VALUE = 1\n",
    "main.py": "from pkg import used\n",
    "deep/__init__.py": "",
    "deep/base.py": '"""Text."""\nVALUE = 1\n',
    "deep/template.md": "text",
}


@pytest.fixture(name="package")
def _package(tmp_path: pathlib.Path) -> pathlib.Path:
    """Write a small package whose modules depend on each other.

    Args:
        tmp_path: Folder of the test.

    Returns:
        Folder of the package.
    """
    package = tmp_path / "pkg"
    (package / "deep").mkdir(parents=True)
    for name, text in _FILES.items():
        (package / name).write_text(text, encoding="utf-8")
    return package


def _has_changed(package: pathlib.Path, name: str, text: str) -> bool:
    """Tell whether changing a file changes the fingerprint of the main module.

    Args:
        package: Folder of the package.
        name: File to change.
        text: Its new content.

    Returns:
        Whether it does.
    """
    before = source_code.compute_fingerprint("pkg.main", package=package)
    (package / name).write_text(text, encoding="utf-8")
    source_code.compute_fingerprint.cache_clear()
    return (
        source_code.compute_fingerprint("pkg.main", package=package) != before
    )


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("main.py", "from pkg import used\nX = 1\n"),
        ("used.py", "from pkg.deep import base\nVALUE = 2\n"),
        ("deep/base.py", '"""Text."""\nVALUE = 2\n'),
        ("deep/__init__.py", "VALUE = 1\n"),
        ("deep/template.md", "other text"),
        ("deep/base.py", '"""Other."""\nVALUE = 1\nprint(__doc__)\n'),
    ],
)
def test_direct_and_indirect_dependencies_count(
    package: pathlib.Path, name: str, text: str
) -> None:
    assert _has_changed(package, name, text)


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("unused.py", "VALUE = 2\n"),
        ("deep/base.py", '"""Other."""\n\n# Comment.\nVALUE = (1)\n'),
    ],
)
def test_other_modules_and_comments_do_not_count(
    package: pathlib.Path, name: str, text: str
) -> None:
    assert not _has_changed(package, name, text)


@pytest.mark.parametrize(
    "text",
    [
        "from . import used\n",
        "import importlib\n",
        "from importlib import import_module\n",
    ],
)
def test_imports_that_cannot_be_followed_are_refused(
    package: pathlib.Path, text: str
) -> None:
    (package / "main.py").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="mports"):
        source_code.compute_fingerprint("pkg.main", package=package)


def test_each_stage_depends_on_what_it_runs() -> None:
    placebo, forecast = (
        source_code.find_dependencies(
            experiment.run.__module__, type(e).__module__
        )
        for e in pipeline.EXPERIMENTS
        if e.name in {"placebo", "forecast of several years"}
    )
    for modules in (placebo, forecast):
        assert "src.modeling.models.learners" in modules
        assert "src.config.settings" in modules
        assert "src.io.writers.result_tables" in modules
        assert not any("publishing" in m or "clients" in m for m in modules)
    assert "src.transforms.climate.shuffling" in placebo
    assert "src.modeling.evaluation.pairs" in forecast
    assert "src.modeling.evaluation.pairs" not in placebo
    assert "src.transforms.eva.cleaning" in source_code.find_dependencies(
        prepare.run.__module__
    )
    assert "src.clients.database" in source_code.find_dependencies(
        load.run.__module__
    )
    assert "src.services.publishing.report.research" in (
        source_code.find_dependencies(report.run.__module__)
    )
