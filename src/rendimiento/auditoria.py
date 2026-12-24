"""Auditoría de las EVA: valores copiados, ajustes uniformes y contraste nacional."""

import numpy as np
import pandas as pd

from rendimiento import config
from rendimiento.datos import fnc

_TOLERANCIA_FACTOR = 0.01
_DECIMALES_PUBLICADOS = 2
# Desde este porcentaje de municipios con el mismo factor, el año se marca como ajustado.
UMBRAL_AJUSTE_PCT = 30.0
# Un registro es atípico si no llega a esta parte del menor de sus dos años vecinos.
_RAZON_ATIPICA = 0.3


def cambios_anuales(datos: pd.DataFrame) -> pd.DataFrame:
    """Empareja cada registro con el del año inmediatamente anterior."""
    columnas = ["cultivo", "cod", "anio", "rend", "cosechada", "produccion"]
    previo = datos[columnas].assign(anio=datos["anio"] + 1)
    pares = datos[columnas].merge(previo, on=["cultivo", "cod", "anio"], suffixes=("", "_prev"))
    pares["factor"] = pares["rend"] / pares["rend_prev"]
    pares["repite_rend"] = (
        pares["rend"].round(_DECIMALES_PUBLICADOS) == pares["rend_prev"].round(_DECIMALES_PUBLICADOS)
    )
    pares["repite_todo"] = (pares["cosechada"] == pares["cosechada_prev"]) & (
        pares["produccion"] == pares["produccion_prev"]
    )
    mediana = pares.groupby(["cultivo", "anio"])["factor"].transform("median")
    pares["mismo_factor"] = (pares["factor"] / mediana - 1).abs() <= _TOLERANCIA_FACTOR
    return pares


def por_anio(datos: pd.DataFrame) -> pd.DataFrame:
    """Resume los cambios de cada año frente al anterior."""
    filas = []
    for (cultivo, anio), g in cambios_anuales(datos).groupby(["cultivo", "anio"]):
        filas.append({
            "cultivo": cultivo, "anio": anio, "n_pares": len(g),
            "pct_repite_rend": 100 * g["repite_rend"].mean(),
            "pct_repite_todo": 100 * g["repite_todo"].mean(),
            "factor_mediano": g["factor"].median(),
            "pct_mismo_factor": 100 * g["mismo_factor"].mean(),
            "correl_anio_anterior": np.corrcoef(g["rend"], g["rend_prev"])[0, 1],
        })
    tabla = pd.DataFrame(filas)
    # Repetir el valor también es «el mismo factor» (1): solo es ajuste si el factor no es 1.
    tabla["ajuste_uniforme"] = (tabla["pct_mismo_factor"] >= UMBRAL_AJUSTE_PCT) & (
        (tabla["factor_mediano"] - 1).abs() > _TOLERANCIA_FACTOR
    )
    return tabla


def valores_atipicos(datos: pd.DataFrame) -> pd.DataFrame:
    """Registros muy por debajo del año anterior y del siguiente a la vez.

    Puede ser un error de digitación o una mala cosecha: no se descartan, solo se listan.
    """
    columnas = ["cultivo", "cod", "anio", "rend"]
    base = datos[columnas]
    for nombre, salto in (("rend_prev", 1), ("rend_sig", -1)):
        vecino = datos[columnas].assign(anio=datos["anio"] + salto)
        base = base.merge(vecino.rename(columns={"rend": nombre}), on=columnas[:3])
    base["razon"] = base["rend"] / base[["rend_prev", "rend_sig"]].min(axis=1)
    return base[base["razon"] <= _RAZON_ATIPICA].reset_index(drop=True)


def serie_nacional(datos: pd.DataFrame) -> pd.DataFrame:
    """Totales nacionales de los registros válidos."""
    tabla = datos.groupby(["cultivo", "anio"], as_index=False).agg(
        produccion=("produccion", "sum"), cosechada=("cosechada", "sum"),
        municipios=("cod", "nunique"),
    )
    tabla["rend_nacional"] = tabla["produccion"] / tabla["cosechada"]
    tabla["millones_sacos_60kg"] = tabla["produccion"] * 1000 / fnc.KG_POR_SACO / 1e6
    return tabla


def contraste_federacion(sin_depurar: pd.DataFrame, mensual_t: pd.Series) -> pd.DataFrame:
    """Compara el total de café de las EVA, sin depurar, con el de la Federación."""
    eva = sin_depurar[sin_depurar["cultivo"] == config.CAFE].groupby("anio")["produccion"].sum()
    por_anio_fnc = mensual_t.groupby(mensual_t.index.year).agg(["sum", "count"])
    completos = por_anio_fnc.loc[por_anio_fnc["count"] == 12, "sum"]
    tabla = pd.DataFrame({"EVA_t": eva, "FNC_t": completos.reindex(eva.index)})
    tabla["EVA/FNC"] = tabla["EVA_t"] / tabla["FNC_t"]
    return tabla.rename_axis("anio").reset_index()
