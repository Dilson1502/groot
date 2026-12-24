"""Contract that every data source follows."""

from collections.abc import Iterable
from typing import Protocol

from src.io.schemas import downloads


class Source(Protocol):
    """An external source: it lists its files but does not download them.

    Attributes:
        name: Name for the log and the report.
        essential: Whether the analysis needs it. When any other source fails,
            the analysis goes on without it and the report says so.
        threads: Files to download at once.
        pause_s: Seconds to wait after each file.
    """

    name: str
    essential: bool
    threads: int
    pause_s: float

    def tasks(self) -> Iterable[downloads.DownloadTask]:
        """Lists the files that make up the source.

        Returns:
            The files to download.
        """
