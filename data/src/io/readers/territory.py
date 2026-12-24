"""Reads territorial datasets: suitability, soils, coca and credit."""

import pathlib

import pandas as pd

from src.config import settings
from src.io import raw_files

SUITABILITY_CLASSES = {
    "Aptitud alta": "high", "Aptitud media": "medium", "Aptitud baja": "low",
    "No apta": "unsuitable", "Exclusión legal": "excluded",
}
_CREDIT_CHAIN = {settings.COFFEE: "Café", settings.COCOA: "Cacao"}
SOIL_VARIABLES = {
    "ph_agua_suelo": "ph", "materia_organica": "organic_matter",
    "fosforo_bray_ii": "phosphorus", "aluminio_intercambiable": "aluminum",
    "calcio_intercambiable": "calcium", "magnesio_intercambiable": "magnesium",
    "potasio_intercambiable": "potassium",
}


def read_suitability(raw: pathlib.Path, crop: str) -> pd.DataFrame:
    """Percentage of each municipality in every official (UPRA) suitability class.

    Raises:
        ValueError: If the source adds a class that is not known here.
    """
    table = pd.read_json(raw / raw_files.SUITABILITY[crop], dtype=str)
    table["level"] = table["aptitud"].map(SUITABILITY_CLASSES)
    if table["level"].isna().any():
        raise ValueError(f"Unknown suitability classes: {set(table['aptitud'])}")
    table["area_ha"] = table["area_ha"].astype(float)
    areas = table.pivot_table(
        index="cod_dane_m", columns="level", values="area_ha", aggfunc="sum", fill_value=0.0
    ).reindex(columns=list(SUITABILITY_CLASSES.values()), fill_value=0.0)
    shares = areas.div(areas.sum(axis=1), axis=0).mul(100)
    return shares.add_prefix("suitability_").rename_axis("code")


def read_soils(raw: pathlib.Path) -> pd.DataFrame:
    """Soil analyses with numeric values.

    Values below the detection limit ("<3,87") are taken as half of that limit.
    """
    table = pd.read_json(raw / raw_files.SOILS, dtype=str)
    soils = table[["departamento", "municipio"]].set_axis(["department", "name"], axis=1)
    for source, target in SOIL_VARIABLES.items():
        text = table[source].fillna("").str.replace(" ", "").str.replace(",", ".")
        below_limit = text.str.startswith("<")
        value = pd.to_numeric(text.str.lstrip("<>"), errors="coerce")
        soils[target] = value.where(~below_limit, value / 2)
    soils["ph"] = soils["ph"].where(soils["ph"].between(3, 10))
    return soils


def read_coca(raw: pathlib.Path) -> pd.Series:
    """Hectares of coca by municipality and year; no record means zero."""
    table = pd.read_json(raw / raw_files.COCA, dtype=str)
    years = [c for c in table.columns if c.startswith("_20")]
    long = table.melt("codmpio", years, "year", "ha")
    long["ha"] = pd.to_numeric(
        long["ha"].astype(str).str.replace(",", "."), errors="coerce").fillna(0.0)
    long["year"] = long["year"].str[1:].astype(int)
    long["code"] = long["codmpio"].str.zfill(5)
    return long.groupby(["code", "year"])["ha"].sum()


def read_credit(raw: pathlib.Path, crop: str) -> pd.Series:
    """FINAGRO credit paid out by municipality and year, in millions of pesos."""
    table = pd.read_json(raw / raw_files.CREDIT, dtype=str)
    table = table[table["cadena"] == _CREDIT_CHAIN[crop]]
    return pd.Series(
        table["valor"].astype(float).to_numpy() / 1e6,
        index=pd.MultiIndex.from_arrays(
            [table["cod_municipio"].str.zfill(5), table["anio"].astype(int)],
            names=["code", "year"]))
