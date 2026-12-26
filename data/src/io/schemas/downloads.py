"""Define the inputs and outputs of the download step."""

from collections.abc import Callable
import dataclasses

Validator = Callable[[bytes], bool]


@dataclasses.dataclass(frozen=True)
class DownloadTask:
    """Describe one file to download.

    Attributes:
        target: Path relative to the raw folder.
        url: Address, or a function that finds it when it changes every month.
        validator: Decides whether the received content is usable.
        params: Query parameters.
        refreshable: Whether the source publishes new versions at the same
            address.
        validity_params: Parameters that force a new download when they change.
    """

    target: str
    url: str | Callable[[], str]
    validator: Validator
    params: tuple[tuple[str, str], ...] = ()
    refreshable: bool = False
    validity_params: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True)
class DataVersion:
    """Identify the version of the raw data in use.

    Attributes:
        content: Changes when any data changes; decides whether the analysis is
            repeated.
        dates: Changes with every download; decides whether the outputs are
            rewritten.
    """

    content: str
    dates: str
