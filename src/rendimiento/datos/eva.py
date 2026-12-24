"""Evaluaciones Agropecuarias Municipales (EVA): lectura, unión y limpieza."""

import dataclasses
import json
import pathlib

import numpy as np
import pandas as pd

from rendimiento import config

ARCHIVO_VIEJA = "eva_2007_2018.json"
ARCHIVO_NUEVA = "eva_desde_2019.json"
# Parte de los registros del año anterior que debe tener un año para darlo por publicado.
_MINIMO_PUBLICADO = 0.8
_COLUMNAS_VIEJA = {
    "c_d_mun": "cod", "a_o": "anio", "cultivo": "cultivo", "rea_sembrada_ha": "sembrada",
    "rea_cosechada_ha": "cosechada", "producci_n_t": "produccion",
}
_COLUMNAS_NUEVA = {
    "c_digo_dane_municipio": "cod", "a_o": "anio", "cultivo": "cultivo",
    "rea_sembrada": "sembrada", "rea_cosechada": "cosechada", "producci_n": "produccion",
}
_CULTIVOS = {"CAFE": config.CAFE, "Café": config.CAFE, "CACAO": config.CACAO,
             "Cacao": config.CACAO}

MOTIVO_SIN_COSECHA = "sin área cosechada"
MOTIVO_SIN_PRODUCCION = "sin producción"
MOTIVO_ESCALA = "departamento y año con rendimientos multiplicados por ~10"
MOTIVO_MAXIMO = f"rendimiento superior a {config.RENDIMIENTO_MAXIMO_T_HA:g} t/ha"

# Rango de veces que un error de coma decimal multiplica el valor de los años vecinos,
# y municipios del mismo departamento que deben tenerlo a la vez.
_VECES_ESCALA = (6.0, 15.0)
_MINIMO_MUNICIPIOS_ESCALA = 5


@dataclasses.dataclass(frozen=True)
class Eva:
    """Registros utilizables y registros descartados con su motivo."""

    validos: pd.DataFrame
    excluidos: pd.DataFrame


def normalizar_codigo(codigos: pd.Series) -> pd.Series:
    """Devuelve códigos DANE de 5 dígitos; la serie antigua pierde el cero inicial."""
    return codigos.astype(str).str.strip().str.zfill(5)


def ultimo_anio(crudos: pathlib.Path) -> int:
    """Último año publicado por completo; decide hasta dónde llega todo el análisis.

    Un año recién abierto, con muchos menos registros que el anterior, no cuenta todavía.
    """
    filas = json.loads((crudos / ARCHIVO_NUEVA).read_text(encoding="utf-8"))
    por_anio = pd.Series([int(f["a_o"]) for f in filas]).value_counts().sort_index()
    ultimo = por_anio.index[-1]
    while (ultimo - 1) in por_anio.index and (
            por_anio[ultimo] < _MINIMO_PUBLICADO * por_anio[ultimo - 1]):
        ultimo -= 1
    return int(ultimo)


def leer(crudos: pathlib.Path) -> pd.DataFrame:
    """Une las dos series con nombres comunes, hasta el último año completo."""
    partes = []
    for archivo, columnas in (
        (ARCHIVO_VIEJA, _COLUMNAS_VIEJA),
        (ARCHIVO_NUEVA, _COLUMNAS_NUEVA),
    ):
        parte = pd.read_json(crudos / archivo, dtype=str)
        partes.append(parte.rename(columns=columnas)[list(columnas.values())])
    datos = pd.concat(partes, ignore_index=True)
    datos["cod"] = normalizar_codigo(datos["cod"])
    datos["cultivo"] = datos["cultivo"].map(_CULTIVOS)
    datos["anio"] = datos["anio"].astype(int)
    datos = datos[datos["anio"] <= ultimo_anio(crudos)].reset_index(drop=True)
    for columna in ("sembrada", "cosechada", "produccion"):
        datos[columna] = pd.to_numeric(datos[columna], errors="coerce")
    if datos.duplicated(["cultivo", "cod", "anio"]).any():
        raise ValueError("Hay municipios repetidos en un mismo cultivo y año")
    return datos.sort_values(["cultivo", "cod", "anio"], ignore_index=True)


def saltos_de_escala(datos: pd.DataFrame) -> pd.Series:
    """Señala registros multiplicados por ~10 en un mismo departamento y año.

    Un registro es sospechoso si multiplica por 6 a 15 el rendimiento del mismo
    municipio en el año anterior y en el siguiente. Solo se señala cuando varios
    municipios del departamento dan ese salto a la vez: uno aislado puede ser real.

    Args:
        datos: Registros con cultivo, cod, anio y rend.

    Returns:
        Serie booleana con el índice de `datos`.
    """
    rend = datos.set_index(["cultivo", "cod", "anio"])["rend"]
    vecinos = pd.concat(
        [
            rend.reindex(pd.MultiIndex.from_arrays(
                [datos["cultivo"], datos["cod"], datos["anio"] + salto])).reset_index(drop=True)
            for salto in (-1, 1)
        ],
        axis=1,
    ).set_index(datos.index)
    veces = pd.concat(
        [datos["rend"] / vecinos.min(axis=1), datos["rend"] / vecinos.max(axis=1)], axis=1
    )
    minimo, maximo = _VECES_ESCALA
    sospechoso = (veces >= minimo).all(axis=1) & (veces <= maximo).all(axis=1)
    en_grupo = sospechoso.groupby(
        [datos["cultivo"], datos["cod"].str[:2], datos["anio"]]
    ).transform("sum")
    return sospechoso & (en_grupo >= _MINIMO_MUNICIPIOS_ESCALA)


def depurar(datos: pd.DataFrame) -> Eva:
    """Separa los registros utilizables de los que no lo son.

    Args:
        datos: Resultado de `leer`.

    Returns:
        Registros válidos con `rend` en t/ha y registros excluidos con su motivo.
    """
    datos = datos.copy()
    cosechada = datos["cosechada"].where(datos["cosechada"] > 0)
    datos["rend"] = datos["produccion"] / cosechada
    # np.select toma la primera condición que se cumple: el orden es la prioridad.
    datos["motivo"] = np.select(
        [
            ~(datos["cosechada"] > 0),
            ~(datos["produccion"] > 0),
            saltos_de_escala(datos),
            datos["rend"] > config.RENDIMIENTO_MAXIMO_T_HA,
        ],
        [MOTIVO_SIN_COSECHA, MOTIVO_SIN_PRODUCCION, MOTIVO_ESCALA, MOTIVO_MAXIMO],
        default="",
    )
    validos = datos[datos["motivo"] == ""].drop(columns="motivo").reset_index(drop=True)
    excluidos = datos[datos["motivo"] != ""].reset_index(drop=True)
    return Eva(validos, excluidos)
