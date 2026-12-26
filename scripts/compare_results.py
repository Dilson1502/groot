"""Compare the result tables with the ones of a Git revision.

A change that should not alter the figures, such as moving code, must report
that every table is equal.
"""

import argparse
import io
import pathlib
import subprocess
import sys

import pandas as pd

_RESULTS = pathlib.Path("docs/results")
# Ignore smaller differences, which come from the rounding of the tables.
_TOLERANCE = 0.001
_PARQUET = ".parquet"


def _list_committed_files(revision: str) -> set[str]:
    """List the result tables of a revision.

    Args:
        revision: Git revision.

    Returns:
        Names of the files.
    """
    command = ["git", "ls-tree", "--name-only", revision, f"{_RESULTS}/"]
    output = subprocess.run(command, check=True, capture_output=True, text=True)
    return {pathlib.PurePath(line).name for line in output.stdout.splitlines()}


def _read_table(name: str, content: bytes) -> pd.DataFrame:
    """Read a table.

    Args:
        name: Name of the file, whose extension tells the format.
        content: Content of the file.

    Returns:
        The table.
    """
    if name.endswith(_PARQUET):
        return pd.read_parquet(io.BytesIO(content))
    return pd.read_csv(io.BytesIO(content), dtype={"code": str})


def _compare_table(name: str, revision: str) -> str:
    """Compare a table with its committed version.

    Args:
        name: Name of the file.
        revision: Git revision.

    Returns:
        What changed, or an empty text when both are equal.
    """
    command = ["git", "show", f"{revision}:{(_RESULTS / name).as_posix()}"]
    old_content = subprocess.run(command, check=True, capture_output=True)
    old = _read_table(name, old_content.stdout)
    new = _read_table(name, (_RESULTS / name).read_bytes())
    try:
        pd.testing.assert_frame_equal(
            old, new, check_exact=False, rtol=0, atol=_TOLERANCE
        )
    except AssertionError as error:
        return str(error)
    return ""


def main() -> None:
    """Print the result for each table and fail when any changed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", nargs="?", default="HEAD")
    revision = parser.parse_args().revision
    committed = _list_committed_files(revision)
    current = {path.name for path in _RESULTS.iterdir()}
    changed = 0
    for name in sorted(committed | current):
        if name not in current:
            message = "missing now"
        elif name not in committed:
            message = "new"
        else:
            message = _compare_table(name, revision)
        changed += bool(message)
        print(f"{name}: {message or 'equal'}")
    if changed:
        sys.exit(f"{changed} tables changed")


if __name__ == "__main__":
    main()
