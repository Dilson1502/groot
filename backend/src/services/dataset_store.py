"""Keeps the published dataset in memory and reloads it when it changes."""

import datetime
import threading
from typing import Protocol

from src.io.schemas import dataset


class DatasetSource(Protocol):
    """Where the dataset comes from. May raise `dataset.DatasetUnavailableError`."""

    def version(self) -> datetime.datetime:
        """Time of the last publication."""

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        """The whole dataset and the time of its publication."""


class DatasetStore:
    """Gives access to the current dataset.

    Assessing a site compares it with every municipality, so the data are kept in memory.
    The pipeline may publish while the backend is running: each access asks the source for
    its version, which is a very small query, and reads everything again if it changed.
    """

    def __init__(self, source: DatasetSource):
        self._source = source
        self._lock = threading.Lock()
        self._version: datetime.datetime | None = None
        self._dataset: dataset.Dataset | None = None

    def get(self) -> dataset.Dataset:
        """Returns the dataset, reading it again only when it was published again.

        Raises:
            dataset.DatasetUnavailableError: If there is nothing to serve.
        """
        version = self._source.version()
        with self._lock:
            if self._dataset is None or version != self._version:
                self._version, self._dataset = self._source.read()
            return self._dataset
