"""Keeps the published dataset in memory and reloads it when it changes."""

import datetime
import threading
from typing import Protocol

from src.io.schemas import dataset


class DatasetSource(Protocol):
    """Where the dataset comes from."""

    def version(self) -> datetime.datetime:
        """Reads the time of the last publication.

        Returns:
            The time.

        Raises:
            DatasetUnavailableError: If there is nothing to read.
        """

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        """Reads the whole dataset.

        Returns:
            The time of its publication and the dataset.

        Raises:
            DatasetUnavailableError: If there is nothing to read.
        """


class DatasetStore:
    """Gives access to the current dataset.

    Assessing a site compares it with every municipality, so the data are kept
    in memory. The pipeline may publish while the backend is running: each
    access asks the source for its version, which is a very small query, and
    reads everything again if it changed.
    """

    def __init__(self, source: DatasetSource) -> None:
        """Creates the store, without reading yet.

        Args:
            source: Where the dataset comes from.
        """
        self._source = source
        self._lock = threading.Lock()
        self._version: datetime.datetime | None = None
        self._dataset: dataset.Dataset | None = None

    def get(self) -> dataset.Dataset:
        """Returns the dataset, reading it only when it was published again.

        Returns:
            The current dataset.

        Raises:
            DatasetUnavailableError: If there is nothing to serve.
        """
        version = self._source.version()
        with self._lock:
            if self._dataset is None or version != self._version:
                self._version, self._dataset = self._source.read()
            return self._dataset
