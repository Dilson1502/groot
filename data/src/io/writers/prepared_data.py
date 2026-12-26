"""Writes the data that the preparation leaves for the later stages."""

import pathlib
import pickle

from src.io.schemas import modeling


def write(path: pathlib.Path, prepared: modeling.PreparedData) -> None:
    """Writes the prepared data.

    Args:
        path: File to write.
        prepared: The data.
    """
    with path.open("wb") as file:
        pickle.dump(prepared, file)
