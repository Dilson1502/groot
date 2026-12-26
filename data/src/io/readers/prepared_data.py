"""Reads the data that the preparation leaves for the later stages."""

import pathlib
import pickle

from src.io.schemas import modeling


def read(path: pathlib.Path) -> modeling.PreparedData:
    """Reads the prepared data.

    Args:
        path: Own file, written by `io.writers.prepared_data`.

    Returns:
        The data.
    """
    with path.open("rb") as file:
        return pickle.load(file)
