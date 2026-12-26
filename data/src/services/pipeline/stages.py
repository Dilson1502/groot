"""Pipeline stages, which are skipped when they are already done."""

from collections.abc import Callable
from collections.abc import Sequence
import dataclasses
import hashlib
import json
import logging
import pathlib
import time
from typing import Protocol

_LOG = logging.getLogger(__name__)
# The text of the research document is a Markdown template.
_CODE_SUFFIXES = (".md", ".py", ".sql")


def code_fingerprint(package: pathlib.Path, exclude: Sequence[str] = ()) -> str:
    """Summarizes the code, to detect results of an earlier version.

    Args:
        package: Package folder.
        exclude: Subfolders or files, relative to the package, that do not
            affect the stage.

    Returns:
        Hexadecimal digest.
    """
    digest = hashlib.sha256()
    files = (f for f in package.rglob("*") if f.suffix in _CODE_SUFFIXES)
    for file in sorted(files):
        relative = file.relative_to(package)
        if not any(relative.is_relative_to(path) for path in exclude):
            digest.update(relative.as_posix().encode())
            digest.update(file.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


class Output(Protocol):
    """Something that a stage produces. Any `pathlib.Path` is one."""

    @property
    def name(self) -> str:
        """Name for the messages."""

    def exists(self) -> bool:
        """Tells whether it has been produced.

        Returns:
            True when it can be used.
        """


@dataclasses.dataclass(frozen=True)
class Stage:
    """One step of the pipeline.

    Attributes:
        name: Name shown in the log.
        outputs: What the stage produces.
        action: Work to do.
        fingerprint: Version of the code and data for which the outputs are
            valid.
    """

    name: str
    outputs: tuple[Output, ...]
    action: Callable[[], None]
    fingerprint: str


class StageRunner:
    """Runs stages in order and remembers which ones finished."""

    def __init__(self, stamps: pathlib.Path, force: bool = False) -> None:
        """Creates the runner.

        Args:
            stamps: Folder with one file per finished stage.
            force: Whether to repeat the finished stages.
        """
        self._stamps = stamps
        self._force = force

    def run(self, stages: Sequence[Stage]) -> None:
        """Runs the pending stages; repeating one repeats the following ones.

        Args:
            stages: Stages in order.

        Raises:
            RuntimeError: If a stage ends without writing all its outputs.
        """
        self._stamps.mkdir(parents=True, exist_ok=True)
        repeat = self._force
        for stage in stages:
            if not repeat and self._is_done(stage):
                _LOG.info("%s: already done", stage.name)
                continue
            repeat = True
            _LOG.info("%s: starting", stage.name)
            start = time.monotonic()
            self._stamp(stage).unlink(missing_ok=True)
            stage.action()
            missing = [o.name for o in stage.outputs if not o.exists()]
            if missing:
                raise RuntimeError(
                    f"{stage.name} finished without writing {missing}"
                )
            self._stamp(stage).write_text(
                json.dumps({"fingerprint": stage.fingerprint}), encoding="utf-8"
            )
            _LOG.info(
                "%s: done in %.0f s", stage.name, time.monotonic() - start
            )

    def _stamp(self, stage: Stage) -> pathlib.Path:
        """Locates the file that marks a stage as finished.

        Args:
            stage: Stage.

        Returns:
            The path of the file.
        """
        return self._stamps / f"{stage.name.replace(' ', '_')}.json"

    def _is_done(self, stage: Stage) -> bool:
        """Tells whether a stage finished with the same code and data.

        Args:
            stage: Stage.

        Returns:
            Whether it can be skipped.
        """
        stamp = self._stamp(stage)
        if not stamp.exists() or not all(o.exists() for o in stage.outputs):
            return False
        return (
            json.loads(stamp.read_text(encoding="utf-8"))["fingerprint"]
            == stage.fingerprint
        )
