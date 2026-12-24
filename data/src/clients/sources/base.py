"""Contract that every data source follows."""

from collections.abc import Iterable
from typing import Protocol

from src.io.schemas import downloads


class Source(Protocol):
    """A source lists its files; it does not know how to download them.

    When a non-essential source fails, the analysis goes on without it and the report
    says so.
    """

    name: str
    essential: bool
    threads: int
    pause_s: float

    def tasks(self) -> Iterable[downloads.DownloadTask]:
        """Returns the files that make up the source."""
