"""Test the downloader, without network."""

from collections.abc import Iterable
import json
import pathlib

import pytest

from src.clients import downloader
from src.clients import http
from src.clients.sources import climate
from src.io import raw_files
from src.io.schemas import downloads


class _FakeClient(http.HttpClient):
    """Deliver fixed content and count the requests."""

    def __init__(self, content: bytes = b"[1]", fails: bool = False) -> None:
        """Create the client.

        Args:
            content: Content of every answer.
            fails: Whether every request fails.
        """
        super().__init__()
        self.requests = 0
        self._content = content
        self._fails = fails

    def get(
        self,
        url: str,
        params: Iterable[tuple[str, str]] = (),
        validator: downloads.Validator = bool,
    ) -> bytes:
        """Count the request and answer it without network.

        Args:
            url: Address, for the error.
            params: Query parameters, which are not used.
            validator: Check of the content, which is not used.

        Returns:
            The fixed content.

        Raises:
            DownloadError: If the client was created to fail.
        """
        del params, validator
        self.requests += 1
        if self._fails:
            raise http.DownloadError(url)
        return self._content


class _FakeSource:
    """List three files that never change."""

    name = "fake"
    essential = True
    threads = 9
    pause_s = 0.0

    def list_tasks(self) -> list[downloads.DownloadTask]:
        """List the files of the source.

        Returns:
            The files to download.
        """
        return [
            downloads.DownloadTask(f"sub/{i}.json", "http://x", http.is_json)
            for i in range(3)
        ]


def test_resumes_without_repeating_downloads(tmp_path: pathlib.Path) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "0.json").write_bytes(b"[0]")
    client = _FakeClient()
    downloader.Downloader(tmp_path, client).run(_FakeSource())
    assert client.requests == 2
    assert (tmp_path / "sub" / "0.json").read_bytes() == b"[0]"


def test_records_the_download_date(tmp_path: pathlib.Path) -> None:
    downloader.Downloader(tmp_path, _FakeClient()).run(_FakeSource())
    log = json.loads(
        (tmp_path / raw_files.DOWNLOAD_LOG).read_text(encoding="utf-8")
    )
    assert set(log) == {"sub/0.json", "sub/1.json", "sub/2.json"}
    assert all(entry["date"] and entry["sha256"] for entry in log.values())


def test_a_failure_stops_the_source_and_leaves_no_files(
    tmp_path: pathlib.Path,
) -> None:
    with pytest.raises(http.DownloadError):
        downloader.Downloader(tmp_path, _FakeClient(fails=True)).run(
            _FakeSource()
        )
    assert not list(tmp_path.glob("sub/*"))


@pytest.mark.parametrize(
    "content, valid",
    [
        (b'[{"a": 1}]', True),
        (b"<html>error</html>", False),
        (b'{"errorCode": "x"}', False),
    ],
)
def test_is_json_rejects_service_errors(content: bytes, valid: bool) -> None:
    assert http.is_json(content) is valid


class _MonthlySource(_FakeSource):
    """List a file that changes every month and one that depends on a year."""

    def __init__(self, end: str = "2025") -> None:
        """Create the source.

        Args:
            end: Last year that the second file asks for.
        """
        self._end = end

    def list_tasks(self) -> list[downloads.DownloadTask]:
        """List the files of the source.

        Returns:
            The files to download.
        """
        return [
            downloads.DownloadTask(
                "month.json", "http://x", http.is_json, refreshable=True
            ),
            downloads.DownloadTask(
                "climate.json",
                "http://x",
                http.is_json,
                (("end", self._end),),
                validity_params=("end",),
            ),
        ]


def _run(
    folder: pathlib.Path,
    content: bytes = b"[1]",
    fails: bool = False,
    end: str = "2025",
    refresh: bool = True,
) -> tuple[_FakeClient, downloader.Downloader]:
    """Download the monthly source with a new client.

    Args:
        folder: Raw data folder.
        content: Content of every answer.
        fails: Whether every request fails.
        end: Last year that the second file asks for.
        refresh: Whether to request refreshable files again.

    Returns:
        The client and the downloader, after the run.
    """
    client = _FakeClient(content, fails)
    runner = downloader.Downloader(folder, client, refresh)
    runner.run(_MonthlySource(end))
    return client, runner


def test_refresh_only_repeats_what_changes_every_month(
    tmp_path: pathlib.Path,
) -> None:
    _run(tmp_path)
    assert _run(tmp_path, refresh=False)[0].requests == 0
    assert _run(tmp_path, b"[2]")[0].requests == 1
    assert (tmp_path / "month.json").read_bytes() == b"[2]"
    assert (tmp_path / "climate.json").read_bytes() == b"[1]"


def test_a_new_year_forces_a_new_climate_download(
    tmp_path: pathlib.Path,
) -> None:
    _run(tmp_path)
    assert _run(tmp_path, end="2026", refresh=False)[0].requests == 1
    with pytest.raises(http.DownloadError):
        _run(tmp_path, end="2027", fails=True, refresh=False)


@pytest.mark.parametrize("content, fails", [(b"[]", False), (b"[1]", True)])
def test_a_failed_or_truncated_refresh_keeps_the_copy(
    tmp_path: pathlib.Path, content: bytes, fails: bool
) -> None:
    _run(tmp_path, b"[1, 2, 3, 4]")
    _, runner = _run(tmp_path, content, fails)
    assert (tmp_path / "month.json").read_bytes() == b"[1, 2, 3, 4]"
    assert set(runner.stale) == {"month.json"}


def test_the_content_version_follows_the_data_and_not_the_date(
    tmp_path: pathlib.Path,
) -> None:
    first = _run(tmp_path)[1].compute_version().content
    assert _run(tmp_path)[1].compute_version().content == first
    assert _run(tmp_path, b"[2]")[1].compute_version().content != first


def test_climate_is_requested_up_to_the_last_yield_year(
    tmp_path: pathlib.Path,
) -> None:
    rows = [{"a_o": str(y)} for y in (2025, 2026) for _ in range(10)]
    (tmp_path / raw_files.EVA_NEW).write_text(
        json.dumps(rows), encoding="utf-8"
    )
    (tmp_path / raw_files.MUNICIPALITIES).write_text(
        json.dumps([
            {
                "cod_mpio": "5001",
                "nom_mpio": "A",
                "dpto": "B",
                "latitud": "6,2",
                "longitud": "-75,5",
            }
        ]),
        encoding="utf-8",
    )
    (task,) = climate.NasaPower(tmp_path).list_tasks()
    assert dict(task.params)["end"] == "2026"
    assert (
        list(climate.Chirps(tmp_path).list_tasks())[-1].target
        == "chirps/202612.tif"
    )
