"""Describe the market sources: Coffee Federation and World Bank prices.

Both publish a spreadsheet whose address changes, so it is read from their page.
"""

from collections.abc import Iterable

from src.clients import http
from src.io import raw_files
from src.io.schemas import downloads

_FEDERATION_PAGE = (
    "https://federaciondecafeteros.org/wp/estadisticas-cafeteras/"
)
_FEDERATION_FILE = r'https?://[^"\s]+/Precios-area-y-produccion[^"\s]*\.xlsx'
_WORLD_BANK_PAGE = "https://www.worldbank.org/en/research/commodity-markets"
_WORLD_BANK_FILE = r'https?://[^"\s]+/CMO-Historical-Data-Monthly\.xlsx'
_WORLD_BANK_FALLBACK = (
    "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
    "related/CMO-Historical-Data-Monthly.xlsx"
)


class CoffeeFederation:
    """Provide the national coffee production, prices and planted area."""

    name = "Coffee Federation"
    essential = True
    threads = 1
    pause_s = 0.0

    def __init__(self, client: http.HttpClient) -> None:
        """Create the source.

        Args:
            client: HTTP client, to find the current address.
        """
        self._client = client

    def list_tasks(self) -> Iterable[downloads.DownloadTask]:
        """List the only file of the source.

        Yields:
            The files to download.
        """
        yield downloads.DownloadTask(
            raw_files.FEDERATION,
            lambda: self._client.find_link(_FEDERATION_PAGE, _FEDERATION_FILE),
            http.is_excel,
            refreshable=True,
        )


class WorldBankPrices:
    """Provide the monthly commodity prices (Pink Sheet)."""

    name = "World Bank prices"
    essential = False
    threads = 1
    pause_s = 0.0

    def __init__(self, client: http.HttpClient) -> None:
        """Create the source.

        Args:
            client: HTTP client, to find the current address.
        """
        self._client = client

    def list_tasks(self) -> Iterable[downloads.DownloadTask]:
        """List the only file of the source.

        Yields:
            The files to download.
        """
        yield downloads.DownloadTask(
            raw_files.WORLD_PRICES,
            self._find_url,
            http.is_excel,
            refreshable=True,
        )

    def _find_url(self) -> str:
        """Find the current address of the workbook.

        Returns:
            The address, or a fixed one when the page does not show it.
        """
        try:
            return self._client.find_link(_WORLD_BANK_PAGE, _WORLD_BANK_FILE)
        except http.DownloadError:
            return _WORLD_BANK_FALLBACK
