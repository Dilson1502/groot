"""Construye la tabla de modelado: una fila por cultivo, municipio y año."""

import dataclasses
import logging
import pathlib

import numpy as np
import pandas as pd

from rendimiento import config
from rendimiento.datos import clima
from rendimiento.datos import contexto

_LOG = logging.getLogger(__name__)

REZAGOS = (1, 2, 3)
UBICACION = ("lat", "lon", "altitud")


@dataclasses.dataclass(frozen=True)
class TablaModelado:
    """Filas de un cultivo y nombres de columna agrupados por bloque.

    Attributes:
        cultivo: CAFE o CACAO.
        filas: cod, anio, rend y todas las variables.
        bloques: Columnas de cada bloque de variables.
        clima_anual: Bloques clima y ENSO de todos los municipios y años, con cod y
            anio en el índice; también cubre años sin registro en las EVA.
    """

    cultivo: str
    filas: pd.DataFrame
    bloques: dict[str, tuple[str, ...]]
    clima_anual: pd.DataFrame

    def columnas(self, *nombres: str) -> tuple[str, ...]:
        """Columnas de varios bloques, en orden y sin repetir."""
        return tuple(dict.fromkeys(c for n in nombres for c in self.bloques[n]))

    def con_filas(self, filas: pd.DataFrame) -> "TablaModelado":
        return dataclasses.replace(self, filas=filas.reset_index(drop=True))


def historial(datos: pd.DataFrame) -> pd.DataFrame:
    """Resume, para cada registro, solo los años anteriores del mismo municipio.

    Args:
        datos: Registros válidos de un cultivo (cod, anio, rend, cosechada, sembrada).

    Returns:
        Variables de historial con el índice de `datos`.
    """
    por_clave = datos.set_index(["cod", "anio"])

    def hace(columna: str, rezago: int) -> np.ndarray:
        indice = pd.MultiIndex.from_arrays([datos["cod"], datos["anio"] - rezago])
        return por_clave[columna].reindex(indice).to_numpy()

    salida = pd.DataFrame({f"lag{k}": hace("rend", k) for k in REZAGOS}, index=datos.index)
    salida["media3"] = salida[[f"lag{k}" for k in REZAGOS]].mean(axis=1)
    ordenado = datos.sort_values(["cod", "anio"])
    previos = ordenado.groupby("cod")["rend"].shift(1).groupby(ordenado["cod"]).expanding()
    salida["media_hist"] = previos.mean().droplevel(0)
    salida["desv_hist"] = previos.std().droplevel(0)
    salida["n_hist"] = ordenado.groupby("cod").cumcount()
    salida["log_cosechada_prev"] = np.log1p(hace("cosechada", 1))
    salida["log_sembrada_prev"] = np.log1p(hace("sembrada", 1))
    return salida


def _alinear(por_municipio_y_anio: pd.DataFrame, datos: pd.DataFrame) -> pd.DataFrame:
    claves = pd.MultiIndex.from_frame(datos[["cod", "anio"]])
    return por_municipio_y_anio.reindex(claves).set_index(datos.index)


class ConstructorTabla:
    """Reúne historial, clima y contexto en una sola tabla por cultivo."""

    def __init__(self, crudos: pathlib.Path, municipios: pd.DataFrame,
                 power: clima.CuboMensual, chirps: clima.CuboMensual | None, oni: pd.Series):
        self._crudos = crudos
        self._municipios = municipios
        self._power = power
        self._chirps = chirps
        self._oni = oni
        self._calendario = clima.calendario_cosecha(crudos)

    def construir(self, validos: pd.DataFrame, cultivo: str) -> TablaModelado:
        """Arma la tabla de un cultivo.

        Args:
            validos: Registros depurados de las EVA (todos los cultivos).
            cultivo: CAFE o CACAO.

        Returns:
            Tabla con los registros que tienen dato el año anterior, para que
            todos los modelos se comparen en las mismas filas.
        """
        datos = validos[validos["cultivo"] == cultivo].reset_index(drop=True)
        clima_anual, enso_anual = self._clima_y_enso(cultivo, int(datos["anio"].min()))
        partes = {
            "historial": historial(datos),
            "ubicacion": contexto.bloque_fijo(
                self._municipios.set_index("cod")[list(UBICACION)], datos),
            "clima": _alinear(clima_anual, datos),
            "enso": _alinear(enso_anual, datos),
            "climatologia": contexto.bloque_fijo(self._climatologia(), datos),
            **self._contexto(cultivo, datos),
        }
        bloques = {nombre: tuple(parte.columns) for nombre, parte in partes.items()}
        # La guía define el historial con coordenadas y altitud incluidas.
        bloques["historial"] += UBICACION
        filas = pd.concat([datos[["cultivo", "cod", "anio", "rend"]], *partes.values()], axis=1)
        filas = filas[filas["lag1"].notna()].reset_index(drop=True)
        return TablaModelado(cultivo, filas, bloques, clima_anual.join(enso_anual))

    def _clima_y_enso(self, cultivo: str, desde: int) -> tuple[pd.DataFrame, pd.DataFrame]:
        anios = range(desde, self._power.anio_final + 1)
        calendario = self._calendario[cultivo]
        por_fase = clima.por_fase(self._power, cultivo, calendario, anios)
        enso = clima.enso_por_fase(self._oni, self._power.codigos, cultivo, calendario, anios)
        return por_fase, enso

    def _lluvia_chirps(self, cultivo: str, desde: int) -> pd.DataFrame:
        anios = range(desde, self._chirps.anio_final + 1)
        return clima.por_fase(self._chirps, cultivo, self._calendario[cultivo], anios)

    def _climatologia(self) -> pd.DataFrame:
        media, _ = self._power.climatologia()
        return pd.DataFrame(
            media.mean(axis=2), index=pd.Index(self._power.codigos, name="cod"),
            columns=[f"nivel_{v}" for v in self._power.variables],
        )

    def _contexto(self, cultivo: str, datos: pd.DataFrame) -> dict[str, pd.DataFrame]:
        """Bloques complementarios; el que no se pudo descargar se omite."""
        por_clave = datos.set_index(["cod", "anio"])["cosechada"]
        previa = por_clave.reindex(pd.MultiIndex.from_arrays([datos["cod"], datos["anio"] - 1]))
        crudos, municipios = self._crudos, self._municipios
        creadores = {
            "aptitud": lambda: contexto.bloque_fijo(contexto.aptitud(crudos, cultivo), datos),
            "suelos": lambda: contexto.bloque_fijo(contexto.suelos(crudos, municipios), datos),
            "coca": lambda: contexto.bloque_coca(crudos, datos),
            "credito": lambda: contexto.bloque_credito(crudos, cultivo, datos, previa),
            "precios": lambda: contexto.bloque_precios(crudos, cultivo, datos),
        }
        if self._chirps is not None:
            creadores["chirps"] = lambda: _alinear(
                self._lluvia_chirps(cultivo, int(datos["anio"].min())), datos)
        if cultivo == config.CAFE:
            creadores["tecnificacion"] = lambda: contexto.bloque_tecnificacion(
                crudos, municipios, datos)
        partes = {}
        for nombre, crear in creadores.items():
            try:
                partes[nombre] = crear()
            except FileNotFoundError as error:
                _LOG.warning("Se omite el bloque %s: falta %s", nombre, error.filename)
        return partes
