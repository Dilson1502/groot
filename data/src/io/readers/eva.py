"""Read the municipal agricultural evaluations (EVA), the source of yields."""

import json
import pathlib

import pandas as pd

from src.config import settings
from src.config import units
from src.io import raw_files
from src.io.readers import raw_table

_OLD_COLUMNS = {
    "c_d_mun": "code",
    "a_o": "year",
    "cultivo": "crop",
    "rea_sembrada_ha": "planted_ha",
    "rea_cosechada_ha": "harvested_ha",
    "producci_n_t": "production_t",
}
_NEW_COLUMNS = {
    "c_digo_dane_municipio": "code",
    "a_o": "year",
    "cultivo": "crop",
    "rea_sembrada": "planted_ha",
    "rea_cosechada": "harvested_ha",
    "producci_n": "production_t",
}
_CROPS = {
    "CAFE": settings.COFFEE,
    "Café": settings.COFFEE,
    "CACAO": settings.COCOA,
    "Cacao": settings.COCOA,
}
# Require this share of the previous year's records to count a year as
# published.
_MIN_PUBLISHED_SHARE = 0.8


def normalize_code(codes: pd.Series) -> pd.Series:
    """Complete municipality codes; the old series drops the leading zero.

    Args:
        codes: Codes as text or numbers.

    Returns:
        Codes with five digits.
    """
    return codes.astype(str).str.strip().str.zfill(units.MUNICIPALITY_DIGITS)


def find_last_complete_year(raw: pathlib.Path) -> int:
    """Find the last fully published year, which bounds the whole analysis.

    A year that has just been opened, with far fewer records than the previous
    one, does not count yet.

    Args:
        raw: Raw data folder.

    Returns:
        The year.
    """
    rows = json.loads((raw / raw_files.EVA_NEW).read_text(encoding="utf-8"))
    per_year = (
        pd.Series([int(r["a_o"]) for r in rows]).value_counts().sort_index()
    )
    last = per_year.index[-1]
    while (last - 1) in per_year.index and (
        per_year[last] < _MIN_PUBLISHED_SHARE * per_year[last - 1]
    ):
        last -= 1
    return int(last)


def read(raw: pathlib.Path) -> pd.DataFrame:
    """Join both series with common names, up to the last complete year.

    Args:
        raw: Raw data folder.

    Returns:
        One row per crop, municipality and year.

    Raises:
        ValueError: If a municipality appears twice for the same crop and year.
    """
    parts = []
    for file, columns in (
        (raw_files.EVA_OLD, _OLD_COLUMNS),
        (raw_files.EVA_NEW, _NEW_COLUMNS),
    ):
        part = raw_table.read(raw / file)
        parts.append(part.rename(columns=columns)[list(columns.values())])
    records = pd.concat(parts, ignore_index=True)
    records["code"] = normalize_code(records["code"])
    records["crop"] = records["crop"].map(_CROPS)
    records["year"] = records["year"].astype(int)
    records = records[
        records["year"] <= find_last_complete_year(raw)
    ].reset_index(drop=True)
    for column in ("planted_ha", "harvested_ha", "production_t"):
        records[column] = pd.to_numeric(records[column], errors="coerce")
    if records.duplicated(["crop", "code", "year"]).any():
        raise ValueError("Repeated municipalities for the same crop and year")
    return records.sort_values(["crop", "code", "year"], ignore_index=True)
