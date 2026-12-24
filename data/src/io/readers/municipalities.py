"""Fixed attributes of each municipality: name, coordinates and elevation."""

import json
import pathlib

import pandas as pd

from src.io import raw_files


def read_catalog(raw: pathlib.Path) -> list[dict]:
    """Municipalities with a 5-digit code and numeric coordinates."""
    rows = json.loads((raw / raw_files.MUNICIPALITIES).read_text(encoding="utf-8"))
    return [
        {
            "code": r["cod_mpio"].zfill(5),
            "name": r["nom_mpio"],
            "department": r["dpto"],
            "lat": float(r["latitud"].replace(",", ".")),
            "lon": float(r["longitud"].replace(",", ".")),
        }
        for r in rows
    ]


def read(raw: pathlib.Path) -> pd.DataFrame:
    """Municipality catalog with the SRTM elevation in meters.

    Raises:
        ValueError: If the elevations do not match the catalog.
    """
    table = pd.DataFrame(read_catalog(raw))
    elevations = []
    for file in sorted((raw / raw_files.ELEVATION_DIR).glob("*.json")):
        response = json.loads(file.read_text(encoding="utf-8"))
        elevations += [point["elevation"] for point in response["results"]]
    if len(elevations) != len(table):
        raise ValueError(f"{len(elevations)} elevations for {len(table)} municipalities")
    table["elevation"] = pd.to_numeric(pd.Series(elevations), errors="coerce")
    return table
