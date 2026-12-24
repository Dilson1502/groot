"""Otros datos abiertos que podrían ayudar a predecir, un bloque por función.

Cada función recibe las claves (cod, anio) y devuelve columnas alineadas con ellas.
Los datos que cambian en el tiempo entran con un año de rezago: es lo que se conoce
antes de la cosecha.
"""

import pathlib

import numpy as np
import pandas as pd

from rendimiento import config
from rendimiento.datos import fnc
from rendimiento.datos import municipios as mod_municipios

_CLASES_APTITUD = {
    "Aptitud alta": "alta", "Aptitud media": "media", "Aptitud baja": "baja",
    "No apta": "no_apta", "Exclusión legal": "exclusion",
}
_ARCHIVO_APTITUD = {config.CAFE: "aptitud_cafe.json", config.CACAO: "aptitud_cacao.json"}
_CADENA = {config.CAFE: "Café", config.CACAO: "Cacao"}
_VARIABLES_SUELO = {
    "ph_agua_suelo": "ph", "materia_organica": "materia_organica", "fosforo_bray_ii": "fosforo",
    "aluminio_intercambiable": "aluminio", "calcio_intercambiable": "calcio",
    "magnesio_intercambiable": "magnesio", "potasio_intercambiable": "potasio",
}
_MINIMO_MUESTRAS_SUELO = 5
# Nombres de la Federación que no coinciden con los de la DIVIPOLA.
_DEPARTAMENTOS_FNC = {
    "GUAJIRA": "LA GUAJIRA", "N SANTANDER": "NORTE DE SANTANDER", "VALLE": "VALLE DEL CAUCA",
}


def aptitud(crudos: pathlib.Path, cultivo: str) -> pd.DataFrame:
    """Hectáreas y porcentaje del municipio en cada clase de aptitud de la UPRA."""
    datos = pd.read_json(crudos / _ARCHIVO_APTITUD[cultivo], dtype=str)
    datos["clase"] = datos["aptitud"].map(_CLASES_APTITUD)
    if datos["clase"].isna().any():
        raise ValueError(f"Clases de aptitud desconocidas: {set(datos['aptitud'])}")
    datos["area_ha"] = datos["area_ha"].astype(float)
    tabla = datos.pivot_table(
        index="cod_dane_m", columns="clase", values="area_ha", aggfunc="sum", fill_value=0.0
    ).reindex(columns=list(_CLASES_APTITUD.values()), fill_value=0.0)
    return tabla.div(tabla.sum(axis=1), axis=0).mul(100).add_prefix("aptitud_").rename_axis("cod")


def suelos(crudos: pathlib.Path, municipios: pd.DataFrame) -> pd.DataFrame:
    """Mediana municipal de los análisis de suelo, cruzada por nombre.

    Los valores bajo el límite de detección («<3,87») se toman como la mitad del límite.
    """
    datos = pd.read_json(crudos / "suelos.json", dtype=str)
    for origen, destino in _VARIABLES_SUELO.items():
        texto = datos[origen].fillna("").str.replace(" ", "").str.replace(",", ".")
        bajo_limite = texto.str.startswith("<")
        valor = pd.to_numeric(texto.str.lstrip("<>"), errors="coerce")
        datos[destino] = valor.where(~bajo_limite, valor / 2)
    datos["ph"] = datos["ph"].where(datos["ph"].between(3, 10))
    clave = ["dep_nombre", "mun_nombre"]
    for tabla in (datos, municipios := municipios.copy()):
        tabla["dep_nombre"] = tabla["departamento"].map(mod_municipios.normalizar_nombre)
        tabla["mun_nombre"] = tabla["municipio"].map(mod_municipios.normalizar_nombre)
    grupos = datos.groupby(clave)
    columnas = list(_VARIABLES_SUELO.values())
    medianas = grupos[columnas].median()[grupos.size() >= _MINIMO_MUESTRAS_SUELO]
    cruzado = municipios[["cod", *clave]].merge(medianas.reset_index(), on=clave)
    return cruzado.set_index("cod")[columnas].add_prefix("suelo_")


def coca(crudos: pathlib.Path) -> pd.Series:
    """Hectáreas de coca por municipio y año; sin registro significa cero."""
    datos = pd.read_json(crudos / "coca.json", dtype=str)
    anios = [c for c in datos.columns if c.startswith("_20")]
    largo = datos.melt("codmpio", anios, "anio", "ha")
    largo["ha"] = pd.to_numeric(
        largo["ha"].astype(str).str.replace(",", "."), errors="coerce"
    ).fillna(0.0)
    largo["anio"] = largo["anio"].str[1:].astype(int)
    largo["cod"] = largo["codmpio"].str.zfill(5)
    return largo.groupby(["cod", "anio"])["ha"].sum()


def credito(crudos: pathlib.Path, cultivo: str) -> pd.Series:
    """Crédito FINAGRO desembolsado por municipio y año, en millones de pesos."""
    datos = pd.read_json(crudos / "credito.json", dtype=str)
    datos = datos[datos["cadena"] == _CADENA[cultivo]]
    return pd.Series(
        datos["valor"].astype(float).to_numpy() / 1e6,
        index=pd.MultiIndex.from_arrays(
            [datos["cod_municipio"].str.zfill(5), datos["anio"].astype(int)], names=["cod", "anio"]
        ),
    )


def _alinear(serie: pd.Series, claves: pd.DataFrame, rezago: int) -> np.ndarray:
    indice = pd.MultiIndex.from_arrays([claves["cod"], claves["anio"] - rezago])
    return serie.reindex(indice).to_numpy()


def bloque_fijo(tabla: pd.DataFrame, claves: pd.DataFrame) -> pd.DataFrame:
    """Repite en cada año los atributos fijos de un municipio."""
    return tabla.reindex(claves["cod"]).set_index(claves.index)


def bloque_coca(crudos: pathlib.Path, claves: pd.DataFrame) -> pd.DataFrame:
    serie = coca(crudos)
    return pd.DataFrame(
        {"coca_ha_prev": np.nan_to_num(_alinear(serie, claves, 1))}, index=claves.index
    )


def bloque_credito(crudos: pathlib.Path, cultivo: str, claves: pd.DataFrame,
                   area_previa: pd.Series) -> pd.DataFrame:
    """Crédito del año anterior por hectárea. FINAGRO publica desde 2020."""
    serie = credito(crudos, cultivo)
    primero = serie.index.get_level_values("anio").min()
    valor = np.nan_to_num(_alinear(serie, claves, 1)) / area_previa.clip(lower=1).to_numpy()
    con_dato = (claves["anio"] - 1 >= primero).to_numpy()
    return pd.DataFrame({"credito_ha_prev": np.where(con_dato, valor, np.nan)}, index=claves.index)


def bloque_precios(crudos: pathlib.Path, cultivo: str, claves: pd.DataFrame) -> pd.DataFrame:
    """Precio del año anterior frente al promedio de los tres previos (logaritmo)."""
    series = {"internacional": fnc.precios_internacionales(crudos)[cultivo]}
    if cultivo == config.CAFE:
        series["interno"] = fnc.precio_interno_mensual(crudos)
    columnas = {}
    for nombre, mensual in series.items():
        anual = np.log(mensual.groupby(mensual.index.year).mean())
        relativo = anual - anual.shift(1).rolling(3).mean()
        columnas[f"precio_{nombre}_prev"] = relativo.reindex(claves["anio"] - 1).to_numpy()
    return pd.DataFrame(columnas, index=claves.index)


def bloque_tecnificacion(
    crudos: pathlib.Path, municipios: pd.DataFrame, claves: pd.DataFrame
) -> pd.DataFrame:
    """Porcentaje departamental de café tradicional y envejecido, un año antes."""
    datos = fnc.tecnificacion(crudos)
    nombres = datos["departamento"].map(mod_municipios.normalizar_nombre)
    datos["departamento"] = nombres.replace(_DEPARTAMENTOS_FNC)
    codigo = {
        mod_municipios.normalizar_nombre(d): c[:2]
        for c, d in zip(municipios["cod"], municipios["departamento"])
    }
    datos["dep"] = datos["departamento"].map(codigo)
    tabla = datos.dropna(subset=["dep"]).pivot_table(
        index=["dep", "anio"], columns="clase", values="miles_ha"
    )
    total = tabla["Total"].where(tabla["Total"] > 0)
    indice = pd.MultiIndex.from_arrays([claves["cod"].str[:2], claves["anio"] - 1])
    return pd.DataFrame(
        {
            "tec_tradicional_prev": (tabla["Tradicional"] / total).reindex(indice).to_numpy(),
            "tec_envejecido_prev": (
                tabla["Tecnificado envejecido"] / total).reindex(indice).to_numpy(),
        },
        index=claves.index,
    )
