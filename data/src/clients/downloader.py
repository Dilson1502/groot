"""Run download tasks with resuming, refreshing and a log of dates."""

from collections.abc import Sequence
import concurrent.futures
import datetime
import hashlib
import json
import logging
import pathlib
import threading
import time
from typing import Any

from src.clients import http
from src.clients.sources import base
from src.io import raw_files
from src.io.schemas import downloads

_LOG = logging.getLogger(__name__)
_MAX_PARALLEL = 5
# Reject a new version that is much smaller: it is usually an incomplete
# response.
_MIN_SIZE_RATIO = 0.7
_FILES_PER_LOG = 100


class Downloader:
    """Save each task once and record when it was downloaded.

    Attributes:
        stale: Files that could not be refreshed, with the reason.
    """

    def __init__(
        self,
        folder: pathlib.Path,
        client: http.HttpClient,
        refresh: bool = False,
    ) -> None:
        """Create the downloader and read the log of earlier downloads.

        Args:
            folder: Raw data folder.
            client: HTTP client.
            refresh: Whether to request refreshable tasks again. When one fails
                or arrives truncated, the previous copy is kept.
        """
        self._folder = folder
        self._client = client
        self._refresh = refresh
        self.stale: dict[str, str] = {}
        self._log_path = folder / raw_files.DOWNLOAD_LOG
        self._entries: dict[str, Any] = {}
        if self._log_path.exists():
            self._entries = json.loads(
                self._log_path.read_text(encoding="utf-8")
            )
        self._lock = threading.Lock()

    def run(self, source: base.Source) -> None:
        """Download whatever is missing from a source.

        Args:
            source: Source to complete.

        Raises:
            DownloadError: If any file could not be downloaded.
        """
        pending = [t for t in source.list_tasks() if self._is_pending(t)]
        if not pending:
            _LOG.info("%s: complete", source.name)
            return
        _LOG.info("%s: %d files to download", source.name, len(pending))
        failures = self._run_in_parallel(source, pending)
        self._save_log()
        if failures:
            raise http.DownloadError(
                f"{source.name}: {len(failures)} failures; first: {failures[0]}"
            )

    def compute_version(self) -> downloads.DataVersion:
        """Summarize the downloaded content and its dates.

        Returns:
            The version of the raw data.
        """
        return downloads.DataVersion(
            self._compute_digest("sha256"), self._compute_digest("date")
        )

    def _compute_digest(self, field: str) -> str:
        """Summarize one field of every entry of the log.

        Args:
            field: Field of the entries.

        Returns:
            Hexadecimal digest.
        """
        parts = [
            f"{target}:{entry[field]}"
            for target, entry in sorted(self._entries.items())
        ]
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()

    def _is_pending(self, task: downloads.DownloadTask) -> bool:
        """Tell whether a task must be downloaded.

        Args:
            task: File to check.

        Returns:
            True when it is missing, outdated or due for a refresh.
        """
        return not self._is_usable(task) or (self._refresh and task.refreshable)

    def _is_usable(self, task: downloads.DownloadTask) -> bool:
        """Tell whether the saved copy exists and answer the current query.

        Args:
            task: File to check.

        Returns:
            Whether the copy can be used.
        """
        if not (self._folder / task.target).exists():
            return False
        saved = self._entries.get(task.target, {}).get("params", {})
        current = dict(task.params)
        return all(
            saved.get(p, current[p]) == current[p] for p in task.validity_params
        )

    def _run_in_parallel(
        self, source: base.Source, pending: Sequence[downloads.DownloadTask]
    ) -> list[BaseException]:
        """Download several files at once.

        Args:
            source: Source that sets the threads and the pause.
            pending: Files to download.

        Returns:
            The errors of the files that failed.
        """
        failures: list[BaseException] = []
        threads = min(source.threads, _MAX_PARALLEL)
        with concurrent.futures.ThreadPoolExecutor(threads) as pool:
            futures = [
                pool.submit(self._download, t, source.pause_s) for t in pending
            ]
            for i, future in enumerate(
                concurrent.futures.as_completed(futures), 1
            ):
                if error := future.exception():
                    failures.append(error)
                if i % _FILES_PER_LOG == 0:
                    _LOG.info("%s: %d/%d", source.name, i, len(pending))
                    self._save_log()
        return failures

    def _download(self, task: downloads.DownloadTask, pause_s: float) -> None:
        """Download one file, or keeps the previous copy when it fails.

        Args:
            task: File to download.
            pause_s: Seconds to wait afterwards.

        Raises:
            DownloadError: If it fails and there is no usable copy.
        """
        try:
            self._store(task, *self._request(task))
        except http.DownloadError as error:
            if not self._is_usable(task):
                raise
            _LOG.warning(
                "%s: keeping the previous copy (%s)", task.target, error
            )
            with self._lock:
                self.stale[task.target] = str(error)
        time.sleep(pause_s)

    def _request(self, task: downloads.DownloadTask) -> tuple[str, bytes]:
        """Request one file.

        Args:
            task: File to request.

        Returns:
            The address used and the content.

        Raises:
            DownloadError: If the content is invalid or arrives truncated.
        """
        url = task.url() if callable(task.url) else task.url
        content = self._client.get(url, task.params, task.validator)
        if self._is_usable(task):
            previous = (self._folder / task.target).stat().st_size
            if len(content) < _MIN_SIZE_RATIO * previous:
                raise http.DownloadError(
                    f"{url}: truncated, {len(content)} of {previous} bytes"
                )
        return url, content

    def _store(
        self, task: downloads.DownloadTask, url: str, content: bytes
    ) -> None:
        """Save the content of a file and records the download.

        Args:
            task: File downloaded.
            url: Address used.
            content: Content received.
        """
        target = self._folder / task.target
        target.parent.mkdir(parents=True, exist_ok=True)
        # Write aside and then rename, so that an interruption leaves no partial
        # files.
        partial = target.with_name(target.name + ".partial")
        partial.write_bytes(content)
        partial.replace(target)
        with self._lock:
            self._entries[task.target] = {
                "url": url,
                "params": dict(task.params),
                "date": datetime.datetime.now(datetime.UTC).isoformat(
                    timespec="seconds"
                ),
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }

    def _save_log(self) -> None:
        """Write the log to disk."""
        with self._lock:
            text = json.dumps(
                self._entries, ensure_ascii=False, indent=1, sort_keys=True
            )
        self._log_path.write_text(text, encoding="utf-8")
