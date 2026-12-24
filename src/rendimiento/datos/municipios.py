"""Atributos fijos de cada municipio: nombre, coordenadas y altitud."""

import json
import pathlib
import unicodedata

import pandas as pd

from rendimiento.descarga import fuentes


def normalizar_nombre(nombre: str) -> str:
    """Quita tildes, signos y espacios repetidos para poder cruzar por nombre."""
    plano = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in plano.upper()).split())


def leer(crudos: pathlib.Path) -> pd.DataFrame:
    """Municipios de la DIVIPOLA con su altitud SRTM en metros."""
    tabla = pd.DataFrame(fuentes.leer_divipola(crudos))
    altitudes = []
    for archivo in sorted((crudos / "altitud").glob("*.json")):
        respuesta = json.loads(archivo.read_text(encoding="utf-8"))
        altitudes += [punto["elevation"] for punto in respuesta["results"]]
    if len(altitudes) != len(tabla):
        raise ValueError(f"{len(altitudes)} altitudes para {len(tabla)} municipios")
    tabla["altitud"] = pd.to_numeric(pd.Series(altitudes), errors="coerce")
    return tabla
