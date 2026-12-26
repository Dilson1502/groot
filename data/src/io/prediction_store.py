"""Keep the predictions of the models that take long to train."""

import os
import pathlib
import time

import numpy as np

_SECONDS_PER_DAY = 86400


class PredictionStore:
    """Keep, in a folder, one file per trained model and predicted rows."""

    def __init__(self, folder: pathlib.Path) -> None:
        """Prepare the access, without creating the folder yet.

        Args:
            folder: Folder of the files.
        """
        self._folder = folder

    def read(self, key: str) -> np.ndarray | None:
        """Read some predictions and records that they are still used.

        Args:
            key: What identifies them.

        Returns:
            The predictions, or None when there are none that can be read.
        """
        path = self._locate(key)
        try:
            values = np.load(path, allow_pickle=False)
            path.touch()
        except (OSError, EOFError, ValueError):
            return None
        return values

    def write(self, key: str, values: np.ndarray) -> None:
        """Save some predictions.

        Args:
            key: What identifies them.
            values: The predictions.
        """
        self._folder.mkdir(parents=True, exist_ok=True)
        # Write aside and then rename: another process never reads half a file.
        partial = self._folder / f"{key}.{os.getpid()}.partial"
        with partial.open("wb") as file:
            np.save(file, values, allow_pickle=False)
        partial.replace(self._locate(key))

    def delete_unused(self, days: float) -> int:
        """Delete what has not been read or written for some time.

        Args:
            days: Days without use.

        Returns:
            Number of deleted files.
        """
        oldest = time.time() - days * _SECONDS_PER_DAY
        unused = [
            path
            for path in self._folder.glob("*")
            if path.stat().st_mtime <= oldest
        ]
        for path in unused:
            path.unlink()
        return len(unused)

    def _locate(self, key: str) -> pathlib.Path:
        """Locate the file of some predictions.

        Args:
            key: What identifies them.

        Returns:
            Its path, which may not exist yet.
        """
        return self._folder / f"{key}.npy"
