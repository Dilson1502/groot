"""Finished stages are skipped and failed ones are not taken as good."""

import pathlib

import pytest

from src.services.pipeline import stages


class _Work:
    """Action that counts its runs and writes its output."""

    def __init__(self, output: pathlib.Path, writes: bool = True) -> None:
        self.runs = 0
        self._output = output
        self._writes = writes

    def __call__(self) -> None:
        self.runs += 1
        if self._writes:
            self._output.write_text("x", encoding="utf-8")


def _stage(
    folder: pathlib.Path, name: str, fingerprint: str = "1", writes: bool = True
) -> tuple[stages.Stage, _Work]:
    output = folder / f"{name}.csv"
    work = _Work(output, writes)
    return stages.Stage(name, (output,), work, fingerprint), work


def test_second_run_skips_everything_and_force_repeats(
    tmp_path: pathlib.Path,
) -> None:
    stage, work = _stage(tmp_path, "a")
    stages.StageRunner(tmp_path / "s").run([stage])
    stages.StageRunner(tmp_path / "s").run([stage])
    assert work.runs == 1
    stages.StageRunner(tmp_path / "s", force=True).run([stage])
    assert work.runs == 2


def test_repeating_a_stage_repeats_the_following_ones(
    tmp_path: pathlib.Path,
) -> None:
    (a, _), (b, work_b) = _stage(tmp_path, "a"), _stage(tmp_path, "b")
    stages.StageRunner(tmp_path / "s").run([a, b])
    (tmp_path / "a.csv").unlink()
    stages.StageRunner(tmp_path / "s").run([a, b])
    assert work_b.runs == 2


def test_a_code_change_invalidates_the_stage(tmp_path: pathlib.Path) -> None:
    stages.StageRunner(tmp_path / "s").run([
        _stage(tmp_path, "a", fingerprint="1")[0]
    ])
    changed, work = _stage(tmp_path, "a", fingerprint="2")
    stages.StageRunner(tmp_path / "s").run([changed])
    assert work.runs == 1


def test_fails_when_an_output_is_missing(tmp_path: pathlib.Path) -> None:
    stage, _ = _stage(tmp_path, "a", writes=False)
    with pytest.raises(RuntimeError, match=r"a\.csv"):
        stages.StageRunner(tmp_path / "s").run([stage])


def test_the_fingerprint_ignores_excluded_folders(
    tmp_path: pathlib.Path,
) -> None:
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "x.py").write_text("1", encoding="utf-8")
    before = stages.code_fingerprint(tmp_path, exclude=("a/b",))
    (tmp_path / "a" / "b" / "y.py").write_text("1", encoding="utf-8")
    assert stages.code_fingerprint(tmp_path, exclude=("a/b",)) == before
    assert stages.code_fingerprint(tmp_path) != before
