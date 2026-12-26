"""Run the pipeline stages, skipping the ones that are already done."""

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


class Output(Protocol):
    """Represent something that a stage produces, such as a `pathlib.Path`."""

    @property
    def name(self) -> str:
        """Give the name for the messages."""

    def exists(self) -> bool:
        """Tell whether it has been produced.

        Returns:
            True when it can be used.
        """


@dataclasses.dataclass(frozen=True)
class Stage:
    """Describe one step of the pipeline.

    Attributes:
        name: Name shown in the log.
        outputs: What the stage produces.
        action: Work to do.
        version: Version of the code and of the data for which the outputs are
            valid.
        inputs: Files of earlier stages that it reads. A stage is repeated when
            their content changes, not when they are written again.
    """

    name: str
    outputs: tuple[Output, ...]
    action: Callable[[], None]
    version: str
    inputs: tuple[pathlib.Path, ...] = ()


class StageRunner:
    """Run stages in order and remember which ones finished."""

    def __init__(self, stamps: pathlib.Path, force: bool = False) -> None:
        """Create the runner.

        Args:
            stamps: Folder with one file per finished stage.
            force: Whether to repeat the finished stages.
        """
        self._stamps = stamps
        self._force = force

    def run(self, stages: Sequence[Stage]) -> None:
        """Run the stages whose code, data or outputs are not the known ones.

        Args:
            stages: Stages in order.

        Raises:
            RuntimeError: If a stage ends without writing all its outputs.
        """
        self._stamps.mkdir(parents=True, exist_ok=True)
        for stage in stages:
            if not self._force and self._is_done(stage):
                _LOG.info("%s: already done", stage.name)
                continue
            _LOG.info("%s: starting", stage.name)
            start = time.monotonic()
            self._locate_stamp(stage).unlink(missing_ok=True)
            # Read before the work, in case something changes meanwhile.
            fingerprint = self._compute_fingerprint(stage)
            stage.action()
            missing = [o.name for o in stage.outputs if not o.exists()]
            if missing:
                raise RuntimeError(
                    f"{stage.name} finished without writing {missing}"
                )
            self._locate_stamp(stage).write_text(
                json.dumps({
                    "fingerprint": fingerprint,
                    "outputs": self._summarize_outputs(stage),
                }),
                encoding="utf-8",
            )
            _LOG.info(
                "%s: done in %.0f s", stage.name, time.monotonic() - start
            )

    def _locate_stamp(self, stage: Stage) -> pathlib.Path:
        """Locate the file that marks a stage as finished.

        Args:
            stage: Stage.

        Returns:
            The path of the file.
        """
        return self._stamps / f"{stage.name.replace(' ', '_')}.json"

    def _is_done(self, stage: Stage) -> bool:
        """Tell whether a stage finished with the same code and data.

        Its files must also be the ones that it wrote: Git replaces the
        delivered tables when the branch changes.

        Args:
            stage: Stage.

        Returns:
            Whether it can be skipped.
        """
        stamp = self._locate_stamp(stage)
        if not stamp.exists() or not all(o.exists() for o in stage.outputs):
            return False
        known = json.loads(stamp.read_text(encoding="utf-8"))
        return known == {
            "fingerprint": self._compute_fingerprint(stage),
            "outputs": self._summarize_outputs(stage),
        }

    def _compute_fingerprint(self, stage: Stage) -> str:
        """Summarize everything that decides the outputs of a stage.

        Args:
            stage: Stage, whose inputs are already written.

        Returns:
            Hexadecimal digest.
        """
        parts = [
            stage.version,
            *(f"{p.name}:{_compute_digest(p)}" for p in stage.inputs),
        ]
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()

    def _summarize_outputs(self, stage: Stage) -> dict[str, str]:
        """Summarize the files that a stage produced.

        Args:
            stage: Finished stage.

        Returns:
            Digest of each file, by name.
        """
        return {
            o.name: _compute_digest(o)
            for o in stage.outputs
            if isinstance(o, pathlib.Path)
        }


def _compute_digest(file: pathlib.Path) -> str:
    """Summarize the content of a file.

    Args:
        file: File.

    Returns:
        Hexadecimal digest.
    """
    with file.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest()
