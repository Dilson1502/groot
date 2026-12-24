"""Reads the published CSV tables back with their internal names."""

import pathlib

import pandas as pd

from src.io.schemas import output_contract


def read_all(folder: pathlib.Path) -> dict[str, pd.DataFrame]:
    """Reads every CSV table: the report and the app use the published figures."""
    return {
        name: output_contract.restore(pd.read_csv(folder / file, dtype={"cod": str}))
        for name, file in output_contract.FILES.items() if file.endswith(".csv")}
