"""Read the delivered tables back."""

import pathlib

import pandas as pd

from src.io.schemas import result_files


def list_files(folder: pathlib.Path) -> tuple[pathlib.Path, ...]:
    """Locate every delivered table.

    Args:
        folder: Folder with the result tables.

    Returns:
        Their paths.
    """
    return tuple(folder / file for file in result_files.FILES.values())


def read_all(folder: pathlib.Path) -> dict[str, pd.DataFrame]:
    """Read every CSV table: the report and the app use the delivered figures.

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


def read_predicted_rows(
    folder: pathlib.Path, scheme: str, model: str
) -> pd.DataFrame:
    """Read which rows a model predicted, without its predictions.

    Args:
        folder: Folder with the result tables.
        scheme: Validation scheme.
        model: Model.

    Returns:
        Crop, code and year of each row.
    """
    return pd.read_parquet(
        folder / result_files.FILES["predictions"],
        columns=["crop", "code", "year"],
        filters=[("scheme", "==", scheme), ("model", "==", model)],
    ).astype({"crop": str, "code": str})
