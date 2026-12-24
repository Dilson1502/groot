"""Clima mensual y su agregación por fase del cultivo."""

import calendar
import dataclasses
import json
import pathlib
import warnings

import numpy as np
import pandas as pd
import rasterio
from rasterio import transform
from rasterio import windows

from rendimiento import config
from rendimiento.descarga import fuentes

_FALTANTE = -999.0
_MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_CALENDARIO_CULTIVO = {"Café": config.CAFE, "Cacao": config.CACAO}

# Meses antes de la cosecha que abarca cada fase (ambos extremos incluidos).
FASES = {
    config.CAFE: {"floracion": (8, 10), "llenado": (2, 7), "cosecha": (0, 1)},
    config.CACAO: {"floracion": (5, 7), "llenado": (1, 4), "cosecha": (0, 0)},
}


@dataclasses.dataclass(frozen=True)
class CuboMensual:
    """Valores mensuales: municipios × variables × meses desde enero de `anio_inicial`."""

    codigos: tuple[str, ...]
    variables: tuple[str, ...]
    anio_inicial: int
    valores: np.ndarray

    @property
    def anio_final(self) -> int:
        return self.anio_inicial + self.valores.shape[2] // 12 - 1

    def climatologia(self) -> tuple[np.ndarray, np.ndarray]:
        """Media y desviación de cada mes del año en el periodo de referencia."""
        inicio, fin = (a - self.anio_inicial for a in config.REFERENCIA_CLIMA)
        por_mes = self.valores.reshape(*self.valores.shape[:2], -1, 12)
        referencia = por_mes[:, :, inicio:fin + 1, :]
        with warnings.catch_warnings():
            # San Andrés y Providencia no tienen humedad del suelo: quedan como faltantes.
            warnings.simplefilter("ignore", RuntimeWarning)
            return np.nanmean(referencia, axis=2), np.nanstd(referencia, axis=2, ddof=1)

    def anomalias(self) -> np.ndarray:
        """Anomalías estandarizadas por municipio, variable y mes del año.

        Una variable sin datos (humedad del suelo en San Andrés) queda en cero.
        """
        media, desviacion = self.climatologia()
        desviacion = np.where(desviacion > 1e-6, desviacion, np.nan)
        por_mes = self.valores.reshape(*self.valores.shape[:2], -1, 12)
        normal = (por_mes - media[:, :, None, :]) / desviacion[:, :, None, :]
        return np.nan_to_num(normal.reshape(self.valores.shape))


def _dias_del_mes(anio_inicial: int, meses: int) -> np.ndarray:
    return np.array(
        [calendar.monthrange(anio_inicial + i // 12, i % 12 + 1)[1] for i in range(meses)]
    )


def leer_power(crudos: pathlib.Path, anio_final: int) -> CuboMensual:
    """Lee NASA POWER hasta `anio_final`; el mes 13 (promedio anual) se omite y la lluvia pasa a mm/mes."""
    archivos = sorted((crudos / "power").glob("*.json"))
    claves = [
        f"{anio}{mes:02d}"
        for anio in range(config.ANIO_INICIAL_CLIMA, anio_final + 1)
        for mes in range(1, 13)
    ]
    valores = np.empty((len(archivos), len(fuentes.VARIABLES_POWER), len(claves)))
    for i, archivo in enumerate(archivos):
        parametros = json.loads(archivo.read_text(encoding="utf-8"))["properties"]["parameter"]
        for j, variable in enumerate(fuentes.VARIABLES_POWER):
            valores[i, j] = [parametros[variable].get(k, _FALTANTE) for k in claves]
    valores[valores == _FALTANTE] = np.nan
    lluvia = fuentes.VARIABLES_POWER.index("PRECTOTCORR")
    valores[:, lluvia] *= _dias_del_mes(config.ANIO_INICIAL_CLIMA, len(claves))
    codigos = tuple(a.stem for a in archivos)
    return CuboMensual(codigos, fuentes.VARIABLES_POWER, config.ANIO_INICIAL_CLIMA, valores)


def _leer_pixeles(archivo: pathlib.Path, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Valor del píxel de cada punto; lee de una vez solo la ventana que los contiene."""
    with rasterio.open(archivo) as imagen:
        fila, columna = (
            np.asarray(v, dtype=int) for v in transform.rowcol(imagen.transform, lon, lat))
        ventana = windows.Window.from_slices(
            (int(fila.min()), int(fila.max()) + 1), (int(columna.min()), int(columna.max()) + 1))
        datos = imagen.read(1, window=ventana)
    return datos[fila - fila.min(), columna - columna.min()].astype(float)


def leer_chirps(
    crudos: pathlib.Path, municipios: pd.DataFrame, anio_final: int
) -> CuboMensual:
    """Extrae la lluvia CHIRPS del píxel de cada cabecera municipal.

    Raises:
        FileNotFoundError: Si faltan meses.
    """
    archivos = [
        crudos / "chirps" / f"{anio}{mes:02d}.tif"
        for anio in range(config.ANIO_INICIAL_CLIMA, anio_final + 1) for mes in range(1, 13)]
    faltan = sum(not a.exists() for a in archivos)
    if faltan:
        raise FileNotFoundError(f"CHIRPS: faltan {faltan} meses de {len(archivos)}")
    lon, lat = municipios["lon"].to_numpy(), municipios["lat"].to_numpy()
    meses = [_leer_pixeles(archivo, lon, lat) for archivo in archivos]
    valores = np.stack(meses, axis=1)[:, None, :]
    valores[valores < 0] = np.nan
    return CuboMensual(
        tuple(municipios["cod"]), ("CHIRPS",), config.ANIO_INICIAL_CLIMA, valores
    )


def leer_oni(crudos: pathlib.Path) -> pd.Series:
    """Índice ONI por mes; cada trimestre móvil se asigna a su mes central."""
    trimestres = ("DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND",
                  "NDJ")
    tabla = pd.read_csv(crudos / "oni.txt", sep=r"\s+")
    meses = [
        pd.Period(year=int(a), month=trimestres.index(t) + 1, freq="M")
        for t, a in zip(tabla["SEAS"], tabla["YR"])
    ]
    return pd.Series(tabla["ANOM"].to_numpy(), index=pd.PeriodIndex(meses))


def calendario_cosecha(crudos: pathlib.Path) -> dict[str, pd.DataFrame]:
    """Reparto mensual de la cosecha por departamento, promedio de los años publicados.

    Returns:
        Por cultivo, una tabla con departamentos en las filas, los meses 0 a 11 en
        las columnas y filas que suman 1. La fila «nacional» es el promedio y sirve
        para los departamentos sin calendario propio.
    """
    datos = pd.read_json(crudos / "calendario.json", dtype=str)
    datos[list(_MESES)] = datos[list(_MESES)].apply(pd.to_numeric, errors="coerce").fillna(0)
    resultado = {}
    for nombre, cultivo in _CALENDARIO_CULTIVO.items():
        propios = datos[datos["cultivo"] == nombre]
        tabla = propios.groupby(propios["c_digo_departamento"].str.zfill(2))[list(_MESES)].mean()
        tabla.columns = range(12)
        tabla = tabla[tabla.sum(axis=1) > 0]
        tabla = tabla.div(tabla.sum(axis=1), axis=0)
        tabla.loc["nacional"] = tabla.mean()
        resultado[cultivo] = tabla
    return resultado


def pesos_de_fase(cosecha: np.ndarray, ventana: tuple[int, int]) -> np.ndarray:
    """Peso de cada mes en una fase, para cosechas repartidas en el año.

    Args:
        cosecha: Fracción cosechada en cada uno de los 12 meses.
        ventana: Meses antes de la cosecha, con ambos extremos incluidos.

    Returns:
        24 pesos que suman 1: del enero del año anterior al diciembre del año.
    """
    pesos = np.zeros(24)
    desde, hasta = ventana
    for mes, fraccion in enumerate(cosecha):
        for antes in range(desde, hasta + 1):
            pesos[12 + mes - antes] += fraccion / (hasta - desde + 1)
    return pesos


def por_fase(
    cubo: CuboMensual, cultivo: str, calendario: pd.DataFrame, anios: range
) -> pd.DataFrame:
    """Agrega las anomalías mensuales por fase, municipio y año.

    Returns:
        Tabla con cod y anio en el índice y una columna `<variable>_<fase>` por combinación.
    """
    anomalias = cubo.anomalias()
    deps = [c[:2] if c[:2] in calendario.index else "nacional" for c in cubo.codigos]
    columnas = {}
    for fase, ventana in FASES[cultivo].items():
        por_dep = {d: pesos_de_fase(calendario.loc[d].to_numpy(), ventana) for d in set(deps)}
        pesos = np.stack([por_dep[d] for d in deps])
        por_anio = []
        for anio in anios:
            inicio = (anio - 1 - cubo.anio_inicial) * 12
            por_anio.append(np.einsum("mvt,mt->mv", anomalias[:, :, inicio:inicio + 24], pesos))
        bloque = np.stack(por_anio, axis=1)
        for j, variable in enumerate(cubo.variables):
            columnas[f"{variable}_{fase}"] = bloque[:, :, j].ravel()
    indice = pd.MultiIndex.from_product([cubo.codigos, anios], names=["cod", "anio"])
    return pd.DataFrame(columnas, index=indice)


def oni_como_cubo(
    oni: pd.Series, codigos: tuple[str, ...], anio_final: int
) -> np.ndarray:
    """Repite el ONI para todos los municipios, alineado con los cubos de clima."""
    meses = pd.period_range(
        f"{config.ANIO_INICIAL_CLIMA}-01", f"{anio_final}-12", freq="M"
    )
    serie = oni.reindex(meses).ffill().to_numpy()
    return np.broadcast_to(serie, (len(codigos), 1, len(meses)))


def enso_por_fase(
    oni: pd.Series, codigos: tuple[str, ...], cultivo: str, calendario: pd.DataFrame,
    anios: range,
) -> pd.DataFrame:
    """ONI medio de cada fase. Ya es una anomalía, así que no se vuelve a estandarizar."""
    cubo = _CuboSinEstandarizar(
        codigos, ("ONI",), config.ANIO_INICIAL_CLIMA, oni_como_cubo(oni, codigos, anios[-1])
    )
    return por_fase(cubo, cultivo, calendario, anios)


class _CuboSinEstandarizar(CuboMensual):
    """Cubo cuyos valores ya vienen expresados como anomalía."""

    def anomalias(self) -> np.ndarray:
        return self.valores
