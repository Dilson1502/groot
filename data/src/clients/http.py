"""HTTP client with retries, and checks for the content it receives."""

from collections.abc import Iterable
import json
import re
import threading
import time

import requests

from src.io.schemas import downloads

_USER_AGENT = "python-requests (agricultural analysis)"
_CONNECT_TIMEOUT_S = 15
_PERMANENT_ERRORS = (400, 401, 403, 404)


class DownloadError(RuntimeError):
    """The source did not deliver valid content after every attempt."""


class HttpClient:
    """GET requests with retries and increasing waits."""

    def __init__(
        self, attempts: int = 5, wait_s: float = 2.0, timeout_s: float = 60.0
    ) -> None:
        """Creates the client.

        Args:
            attempts: Number of times each request is tried.
            wait_s: Seconds before the second attempt; they double each time.
            timeout_s: Seconds to wait for a response.
        """
        self._attempts = attempts
        self._wait_s = wait_s
        self._timeout_s = timeout_s
        self._local = threading.local()

    def _session(self) -> requests.Session:
        """Gives each thread a session of its own.

        Returns:
            The session of the current thread.
        """
        if not hasattr(self._local, "session"):
            self._local.session = requests.Session()
            self._local.session.headers["User-Agent"] = _USER_AGENT
        return self._local.session

    def get(
        self,
        url: str,
        params: Iterable[tuple[str, str]] = (),
        validator: downloads.Validator = bool,
    ) -> bytes:
        """Downloads an address and checks its content.

        Args:
            url: Address.
            params: Query parameters.
            validator: Decides whether the content is usable.

        Returns:
            The content.

        Raises:
            DownloadError: If no attempt delivers valid content.
        """
        reason = ""
        for attempt in range(self._attempts):
            if attempt:
                time.sleep(self._wait_s * 2 ** (attempt - 1))
            try:
                response = self._session().get(
                    url,
                    params=list(params),
                    timeout=(_CONNECT_TIMEOUT_S, self._timeout_s),
                )
            except requests.RequestException as error:
                reason = type(error).__name__
                continue
            if response.status_code == 200 and validator(response.content):
                return response.content
            reason = f"HTTP {response.status_code}"
            if response.status_code in _PERMANENT_ERRORS:
                break
        raise DownloadError(f"{url}: {reason or 'invalid content'}")

    def find_link(self, page: str, pattern: str) -> str:
        """Finds the first link of a page that matches a pattern.

        Args:
            page: Address of the page.
            pattern: Regular expression of the link.

        Returns:
            The link.

        Raises:
            DownloadError: If the page fails or has no such link.
        """
        text = self.get(page).decode("utf-8", "replace")
        found = re.search(pattern, text, re.IGNORECASE)
        if not found:
            raise DownloadError(f"{page}: file link not found")
        return found.group(0)


def is_json(content: bytes) -> bool:
    """Checks that the content is JSON and not an error from the service.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    try:
        body = json.loads(content)
    except ValueError:
        return False
    return not (
        isinstance(body, dict) and ("errorCode" in body or "error" in body)
    )


def is_tiff(content: bytes) -> bool:
    """Checks that the content is a TIFF image.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    return content[:4] in (b"II*\x00", b"MM\x00*")


def is_excel(content: bytes) -> bool:
    """Checks that the content is an Excel workbook.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    return content[:2] == b"PK"


def is_text(content: bytes) -> bool:
    """Checks that the content is plain text and not a web page.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    return len(content) > 100 and b"<html" not in content[:500].lower()
