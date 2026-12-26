"""Read territorial datasets: suitability, soils and credit."""

import pathlib

import pandas as pd

from src.config import settings
from src.config import units
from src.io import raw_files
from src.io.readers import raw_table

SUITABILITY_CLASSES = {
    "Aptitud alta": "high",
    "Aptitud media": "medium",
    "Aptitud baja": "low",
    "No apta": "unsuitable",
    "Exclusión legal": "excluded",
}
_CREDIT_CHAIN = {settings.COFFEE: "Café", settings.COCOA: "Cacao"}
SOIL_VARIABLES = {
    "ph_agua_suelo": "ph",
    "materia_organica": "organic_matter",
    "fosforo_bray_ii": "phosphorus",
    "aluminio_intercambiable": "aluminum",
    "calcio_intercambiable": "calcium",
    "magnesio_intercambiable": "magnesium",
    "potasio_intercambiable": "potassium",
}


# Take this share of the detection limit for the values below it.
_BELOW_LIMIT_SHARE = 0.5
# Leave out the pH values outside this range.
_PH_RANGE = (3, 10)


def read_suitability(raw: pathlib.Path, crop: str) -> pd.DataFrame:
    """Read how much of each municipality is in every UPRA class.

    Args:
        raw: Raw data folder.
        crop: Crop.

    Returns:
        Percentage of the area, with codes as rows and classes as columns.

    Raises:
        ValueError: If the source adds a class that is not known here.
    """
    table = raw_table.read(raw / raw_files.SUITABILITY[crop])
    table["level"] = table["aptitud"].map(SUITABILITY_CLASSES)
    if table["level"].isna().any():
        raise ValueError(
            f"Unknown suitability classes: {set(table['aptitud'])}"
        )
    table["area_ha"] = table["area_ha"].astype(float)
    areas = table.pivot_table(
        index="cod_dane_m",
        columns="level",
        values="area_ha",
        aggfunc="sum",
        fill_value=0.0,
    ).reindex(columns=list(SUITABILITY_CLASSES.values()), fill_value=0.0)
    shares = areas.div(areas.sum(axis=1), axis=0).mul(units.PERCENT)
    return shares.add_prefix("suitability_").rename_axis("code")


def read_soils(raw: pathlib.Path) -> pd.DataFrame:
    """Read the soil analyses.

    Values below the detection limit ("<3,87") are taken as half of that limit.

    Args:
        raw: Raw data folder.

    Returns:
        Numeric values, one row per sample.
    """
    table = raw_table.read(raw / raw_files.SOILS)
    soils = table[["departamento", "municipio"]].set_axis(
        ["department", "name"], axis=1
    )
    for source, target in SOIL_VARIABLES.items():
        text = (
            table[source].fillna("").str.replace(" ", "").str.replace(",", ".")
        )
        below_limit = text.str.startswith("<")
        value = pd.to_numeric(text.str.lstrip("<>"), errors="coerce")
        soils[target] = value.where(~below_limit, value * _BELOW_LIMIT_SHARE)
    soils["ph"] = soils["ph"].where(soils["ph"].between(*_PH_RANGE))
    return soils


def read_credit(raw: pathlib.Path, crop: str) -> pd.Series:
    """Read the FINAGRO credit paid out.

    Args:
        raw: Raw data folder.
        crop: Crop.

    Returns:
        Millions of pesos by municipality and year.
    """
    table = raw_table.read(raw / raw_files.CREDIT)
    table = table[table["cadena"] == _CREDIT_CHAIN[crop]]
    return pd.Series(
        table["valor"].astype(float).to_numpy() / units.MILLION,
        index=pd.MultiIndex.from_arrays(
            [
                table["cod_municipio"].str.zfill(units.MUNICIPALITY_DIGITS),
                table["anio"].astype(int),
            ],
            names=["code", "year"],
        ),
    )
