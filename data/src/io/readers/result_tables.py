"""Reads the delivered CSV tables back."""

import pathlib

import pandas as pd

from src.io.schemas import result_files


def read_all(folder: pathlib.Path) -> dict[str, pd.DataFrame]:
    """Reads every CSV table: the report and the app use the delivered figures.

    Args:
        folder: Folder with the result tables.

    Returns:
        The tables, by name.
    """
    return {
        name: pd.read_csv(folder / file, dtype={"code": str})
        for name, file in result_files.FILES.items()
        if file.endswith(".csv")
    }
