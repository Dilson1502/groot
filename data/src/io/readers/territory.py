"""Reads territorial datasets: suitability, soils, coca and credit."""

import pathlib

import pandas as pd

from src.config import settings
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


def read_suitability(raw: pathlib.Path, crop: str) -> pd.DataFrame:
    """Reads how much of each municipality is in every UPRA class.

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
    shares = areas.div(areas.sum(axis=1), axis=0).mul(100)
    return shares.add_prefix("suitability_").rename_axis("code")


def read_soils(raw: pathlib.Path) -> pd.DataFrame:
    """Reads the soil analyses.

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
        soils[target] = value.where(~below_limit, value / 2)
    soils["ph"] = soils["ph"].where(soils["ph"].between(3, 10))
    return soils


def read_coca(raw: pathlib.Path) -> pd.Series:
    """Reads the area of coca; no record means zero.

    Args:
        raw: Raw data folder.

    Returns:
        Hectares by municipality and year.
    """
    table = raw_table.read(raw / raw_files.COCA)
    years = [c for c in table.columns if c.startswith("_20")]
    long = table.melt("codmpio", years, "year", "ha")
    long["ha"] = pd.to_numeric(
        long["ha"].astype(str).str.replace(",", "."), errors="coerce"
    ).fillna(0.0)
    long["year"] = long["year"].str[1:].astype(int)
    long["code"] = long["codmpio"].str.zfill(5)
    return long.groupby(["code", "year"])["ha"].sum()


def read_credit(raw: pathlib.Path, crop: str) -> pd.Series:
    """Reads the FINAGRO credit paid out.

    Args:
        raw: Raw data folder.
        crop: Crop.

    Returns:
        Millions of pesos by municipality and year.
    """
    table = raw_table.read(raw / raw_files.CREDIT)
    table = table[table["cadena"] == _CREDIT_CHAIN[crop]]
    return pd.Series(
        table["valor"].astype(float).to_numpy() / 1e6,
        index=pd.MultiIndex.from_arrays(
            [table["cod_municipio"].str.zfill(5), table["anio"].astype(int)],
            names=["code", "year"],
        ),
    )
