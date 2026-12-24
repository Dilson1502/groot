"""Runs download tasks with resuming, refreshing and a log of dates."""

import concurrent.futures
import datetime
import hashlib
import json
import logging
import pathlib
import threading
import time
from collections.abc import Sequence

from src.clients import http
from src.clients.sources import base
from src.io import raw_files
from src.io.schemas import downloads

_LOG = logging.getLogger(__name__)
_MAX_PARALLEL = 5
# A new version that is much smaller is usually an incomplete response.
_MIN_SIZE_RATIO = 0.7


class Downloader:
    """Saves each task once and records when it was downloaded.

    Args:
        folder: Raw data folder.
        client: HTTP client.
        refresh: If true, requests refreshable tasks again. When one fails or arrives
            truncated, the previous copy is kept.
    """

    def __init__(self, folder: pathlib.Path, client: http.HttpClient, refresh: bool = False):
        self._folder = folder
        self._client = client
        self._refresh = refresh
        self.stale: dict[str, str] = {}
        self._log_path = folder / raw_files.DOWNLOAD_LOG
        self._entries = {}
        if self._log_path.exists():
            self._entries = json.loads(self._log_path.read_text(encoding="utf-8"))
        self._lock = threading.Lock()

    def run(self, source: base.Source) -> None:
        """Downloads whatever is missing from a source.

        Raises:
            DownloadError: If any file could not be downloaded.
        """
        pending = [t for t in source.tasks() if self._is_pending(t)]
        if not pending:
            _LOG.info("%s: complete", source.name)
            return
        _LOG.info("%s: %d files to download", source.name, len(pending))
        failures = self._run_in_parallel(source, pending)
        self._save_log()
        if failures:
            raise http.DownloadError(
                f"{source.name}: {len(failures)} failures; first: {failures[0]}")

    def version(self) -> downloads.DataVersion:
        """Summarizes the downloaded content and its dates."""
        return downloads.DataVersion(self._digest("sha256"), self._digest("date"))

    def _digest(self, field: str) -> str:
        parts = [f"{target}:{entry[field]}" for target, entry in sorted(self._entries.items())]
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()

    def _is_pending(self, task: downloads.DownloadTask) -> bool:
        return not self._is_usable(task) or (self._refresh and task.refreshable)

    def _is_usable(self, task: downloads.DownloadTask) -> bool:
        """Tells whether the saved copy exists and answers the current query."""
        if not (self._folder / task.target).exists():
            return False
        saved = self._entries.get(task.target, {}).get("params", {})
        current = dict(task.params)
        return all(saved.get(p, current[p]) == current[p] for p in task.validity_params)

    def _run_in_parallel(
        self, source: base.Source, pending: Sequence[downloads.DownloadTask]
    ) -> list[BaseException]:
        failures = []
        threads = min(source.threads, _MAX_PARALLEL)
        with concurrent.futures.ThreadPoolExecutor(threads) as pool:
            futures = [pool.submit(self._download, t, source.pause_s) for t in pending]
            for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
                if future.exception():
                    failures.append(future.exception())
                if i % 100 == 0:
                    _LOG.info("%s: %d/%d", source.name, i, len(pending))
                    self._save_log()
        return failures

    def _download(self, task: downloads.DownloadTask, pause_s: float) -> None:
        try:
            self._store(task, *self._request(task))
        except http.DownloadError as error:
            if not self._is_usable(task):
                raise
            _LOG.warning("%s: keeping the previous copy (%s)", task.target, error)
            with self._lock:
                self.stale[task.target] = str(error)
        time.sleep(pause_s)

    def _request(self, task: downloads.DownloadTask) -> tuple[str, bytes]:
        """Returns the address and the content, unless it arrives truncated."""
        url = task.url() if callable(task.url) else task.url
        content = self._client.get(url, task.params, task.validator)
        if self._is_usable(task):
            previous = (self._folder / task.target).stat().st_size
            if len(content) < _MIN_SIZE_RATIO * previous:
                raise http.DownloadError(
                    f"{url}: truncated, {len(content)} of {previous} bytes")
        return url, content

    def _store(self, task: downloads.DownloadTask, url: str, content: bytes) -> None:
        target = self._folder / task.target
        target.parent.mkdir(parents=True, exist_ok=True)
        # Written aside and then renamed: an interruption leaves no partial files.
        partial = target.with_name(target.name + ".partial")
        partial.write_bytes(content)
        partial.replace(target)
        with self._lock:
            self._entries[task.target] = {
                "url": url,
                "params": dict(task.params),
                "date": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }

    def _save_log(self) -> None:
        with self._lock:
            text = json.dumps(self._entries, ensure_ascii=False, indent=1, sort_keys=True)
        self._log_path.write_text(text, encoding="utf-8")
