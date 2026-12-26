"""Test that finished stages are skipped and failed ones are repeated."""

import pathlib

import pytest

from src.services.pipeline import stages


class _Work:
    """Count the runs of an action that writes its output."""

    def __init__(self, output: pathlib.Path, writes: bool = True) -> None:
        """Create the action.

        Args:
            output: File to write.
            writes: Whether it writes the file.
        """
        self.runs = 0
        self._output = output
        self._writes = writes

    def __call__(self) -> None:
        """Count the run and write the output."""
        self.runs += 1
        if self._writes:
            self._output.write_text("x", encoding="utf-8")


def _build_stage(
    folder: pathlib.Path,
    name: str,
    version: str = "1",
    writes: bool = True,
    inputs: tuple[pathlib.Path, ...] = (),
) -> tuple[stages.Stage, _Work]:
    """Build a stage with one output, and its work.

    Args:
        folder: Folder of the output.
        name: Name of the stage and of its output.
        version: Version of its code and data.
        writes: Whether it writes its output.
        inputs: Files that it reads.

    Returns:
        The stage and its work.
    """
    output = folder / f"{name}.csv"
    work = _Work(output, writes)
    return stages.Stage(name, (output,), work, version, inputs), work


def test_second_run_skips_everything_and_force_repeats(
    tmp_path: pathlib.Path,
) -> None:
    stage, work = _build_stage(tmp_path, "a")
    stages.StageRunner(tmp_path / "s").run([stage])
    stages.StageRunner(tmp_path / "s").run([stage])
    assert work.runs == 1
    stages.StageRunner(tmp_path / "s", force=True).run([stage])
    assert work.runs == 2


def test_a_stage_is_only_repeated_when_its_inputs_change(
    tmp_path: pathlib.Path,
) -> None:
    source = tmp_path / "source.csv"
    source.write_text("1", encoding="utf-8")
    dependent, work = _build_stage(tmp_path, "a", inputs=(source,))
    unrelated, other_work = _build_stage(tmp_path, "b")
    runner = stages.StageRunner(tmp_path / "s")
    runner.run([dependent, unrelated])
    source.write_text("1", encoding="utf-8")  # Write it again, but equal.
    runner.run([dependent, unrelated])
    assert (work.runs, other_work.runs) == (1, 1)
    source.write_text("2", encoding="utf-8")
    runner.run([dependent, unrelated])
    assert (work.runs, other_work.runs) == (2, 1)


def test_a_changed_or_missing_output_repeats_its_stage(
    tmp_path: pathlib.Path,
) -> None:
    (a, work_a), (b, work_b) = (
        _build_stage(tmp_path, "a"),
        _build_stage(tmp_path, "b"),
    )
    runner = stages.StageRunner(tmp_path / "s")
    runner.run([a, b])
    (tmp_path / "a.csv").write_text("other branch", encoding="utf-8")
    runner.run([a, b])
    assert (work_a.runs, work_b.runs) == (2, 1)
    (tmp_path / "b.csv").unlink()
    runner.run([a, b])
    assert (work_a.runs, work_b.runs) == (2, 2)


def test_a_code_change_invalidates_the_stage(tmp_path: pathlib.Path) -> None:
    stages.StageRunner(tmp_path / "s").run([
        _build_stage(tmp_path, "a", version="1")[0]
    ])
    changed, work = _build_stage(tmp_path, "a", version="2")
    stages.StageRunner(tmp_path / "s").run([changed])
    assert work.runs == 1


def test_fails_when_an_output_is_missing(tmp_path: pathlib.Path) -> None:
    stage, _ = _build_stage(tmp_path, "a", writes=False)
    with pytest.raises(RuntimeError, match=r"a\.csv"):
        stages.StageRunner(tmp_path / "s").run([stage])


def test_an_interrupted_stage_is_not_taken_as_finished(
    tmp_path: pathlib.Path,
) -> None:
    stage, work = _build_stage(tmp_path, "a")
    runner = stages.StageRunner(tmp_path / "s")
    runner.run([stage])

    def fail() -> None:
        """Stop as an interrupted stage does.

        Raises:
            OSError: Always.
        """
        raise OSError

    broken = stages.Stage("a", stage.outputs, fail, "2")
    with pytest.raises(OSError):
        runner.run([broken])
    runner.run([stage])
    assert work.runs == 2
