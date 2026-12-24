"""Reads the JSON tables of the open data portal."""

import pathlib

import pandas as pd


def read(path: pathlib.Path) -> pd.DataFrame:
    """Reads a table with every value as text, so codes keep their zeros.

    Args:
        path: JSON file with a list of records.

    Returns:
        One row per record.
    """
    # The type stubs of pandas do not know that `dtype` accepts a single type.
    return pd.read_json(path, dtype=str)  # type: ignore[call-overload]
