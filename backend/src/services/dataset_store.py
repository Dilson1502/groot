"""Keep the published dataset in memory and reload it when it changes."""

import datetime
import threading
from typing import Protocol

from src.io.schemas import dataset


class DatasetSource(Protocol):
    """Provide the dataset, wherever it comes from."""

    def read_version(self) -> datetime.datetime:
        """Read the time of the last publication.

        Returns:
            The time.

        Raises:
            DatasetUnavailableError: If there is nothing to read.
        """

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        """Read the whole dataset.

        Returns:
            The time of its publication and the dataset.

        Raises:
            DatasetUnavailableError: If there is nothing to read.
        """


class DatasetStore:
    """Give access to the current dataset.

    Assessing a site compares it with every municipality, so the data are kept
    in memory. The pipeline may publish while the backend is running: each
    access asks the source for its version, which is a very small query, and
    reads everything again if it changed.
    """

    def __init__(self, source: DatasetSource) -> None:
        """Create the store, without reading yet.

        Args:
            source: Where the dataset comes from.
        """
        self._source = source
        self._lock = threading.Lock()
        self._version: datetime.datetime | None = None
        self._dataset: dataset.Dataset | None = None

    def get(self) -> dataset.Dataset:
        """Return the dataset, reading it only when it was published again.

        Returns:
            The current dataset.

        Raises:
            DatasetUnavailableError: If there is nothing to serve.
        """
        version = self._source.read_version()
        with self._lock:
            if self._dataset is None or version != self._version:
                self._version, self._dataset = self._source.read()
            return self._dataset
