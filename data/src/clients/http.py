"""Request addresses with retries and check the content received."""

from collections.abc import Iterable
import http
import json
import re
import threading
import time

import requests

from src.io.schemas import downloads

_USER_AGENT = "python-requests (agricultural analysis)"
_CONNECT_TIMEOUT_S = 15
_PERMANENT_ERRORS = (
    http.HTTPStatus.BAD_REQUEST,
    http.HTTPStatus.UNAUTHORIZED,
    http.HTTPStatus.FORBIDDEN,
    http.HTTPStatus.NOT_FOUND,
)
_ATTEMPTS = 5
_WAIT_S = 2.0
_TIMEOUT_S = 60.0
# Recognize each format by its first bytes.
_TIFF_MARKS = (b"II*\x00", b"MM\x00*")
_EXCEL_MARK = b"PK"
_HTML_MARK = b"<html"
_HTML_SEARCH_BYTES = 500
_MIN_TEXT_BYTES = 100


class DownloadError(RuntimeError):
    """Tell that a source did not deliver valid content after every attempt."""


class HttpClient:
    """Send GET requests with retries and increasing waits."""

    def __init__(
        self,
        attempts: int = _ATTEMPTS,
        wait_s: float = _WAIT_S,
        timeout_s: float = _TIMEOUT_S,
    ) -> None:
        """Create the client.

        Args:
            attempts: Number of times each request is tried.
            wait_s: Seconds before the second attempt; they double each time.
            timeout_s: Seconds to wait for a response.
        """
        self._attempts = attempts
        self._wait_s = wait_s
        self._timeout_s = timeout_s
        self._local = threading.local()

    def _get_session(self) -> requests.Session:
        """Give each thread a session of its own.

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
        """Download an address and check its content.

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
                response = self._get_session().get(
                    url,
                    params=list(params),
                    timeout=(_CONNECT_TIMEOUT_S, self._timeout_s),
                )
            except requests.RequestException as error:
                reason = type(error).__name__
                continue
            is_ok = response.status_code == http.HTTPStatus.OK
            if is_ok and validator(response.content):
                return response.content
            reason = f"HTTP {response.status_code}"
            if response.status_code in _PERMANENT_ERRORS:
                break
        raise DownloadError(f"{url}: {reason or 'invalid content'}")

    def find_link(self, page: str, pattern: str) -> str:
        """Find the first link of a page that matches a pattern.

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
    """Check that the content is JSON and not an error from the service.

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
    """Check that the content is a TIFF image.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    return content.startswith(_TIFF_MARKS)


def is_excel(content: bytes) -> bool:
    """Check that the content is an Excel workbook.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    return content.startswith(_EXCEL_MARK)


def is_text(content: bytes) -> bool:
    """Check that the content is plain text and not a web page.

    Args:
        content: Content received.

    Returns:
        Whether it is usable.
    """
    start = content[:_HTML_SEARCH_BYTES].lower()
    return len(content) > _MIN_TEXT_BYTES and _HTML_MARK not in start
