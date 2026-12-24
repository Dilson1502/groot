"""Interfaz de los experimentos y utilidades que comparten."""

import dataclasses
from collections.abc import Mapping
from typing import Protocol

import pandas as pd

from rendimiento.datos import variables
from rendimiento.validacion import metricas

TODO = "todo"


@dataclasses.dataclass(frozen=True)
class Contexto:
    """Datos ya preparados que reciben todos los experimentos.

    Attributes:
        validos: Registros depurados de las EVA.
        municipios: Atributos fijos de cada municipio.
        tablas: Tabla de modelado por cultivo.
        aptitud: Porcentaje por clase de aptitud, por cultivo.
        eva_nacional_t: Total anual de café en las EVA, sin depurar.
        fnc_mensual_t: Producción mensual de la Federación.
        anios_ajuste: Años con ajuste uniforme, por cultivo.
    """

    validos: pd.DataFrame
    municipios: pd.DataFrame
    tablas: Mapping[str, variables.TablaModelado]
    aptitud: Mapping[str, pd.DataFrame]
    eva_nacional_t: pd.Series
    fnc_mensual_t: pd.Series
    anios_ajuste: Mapping[str, tuple[int, ...]]


class Experimento(Protocol):
    """Produce tablas de resultados; la clave es el nombre del archivo."""

    nombre: str

    def ejecutar(self, contexto: Contexto) -> dict[str, pd.DataFrame]:
        """Corre el experimento completo."""


def fila_aporte(ancha: pd.DataFrame, sin: str, con: str) -> dict[str, float]:
    """Aporte de un modelo sobre otro, en columnas de los CSV.

    Args:
        ancha: Resultado de `evaluador.en_columnas`.
        sin: Modelo sin el bloque.
        con: Modelo con el bloque.
    """
    cambio = metricas.aporte(
        ancha["real"].to_numpy(), ancha[sin].to_numpy(), ancha[con].to_numpy(),
        ancha.index.get_level_values("anio").to_numpy(),
        ancha.index.get_level_values("cod").to_numpy(),
    )
    return {
        "n": len(ancha), "R2_sin": cambio.r2_sin, "R2_con": cambio.r2_con,
        "delta_R2": cambio.delta, "ic_inf": cambio.ic_inf, "ic_sup": cambio.ic_sup,
    }


def subconjuntos(ancha: pd.DataFrame, anios_ajuste: tuple[int, ...]) -> dict[str, pd.DataFrame]:
    """Recortes por años de unas mismas predicciones."""
    anio = ancha.index.get_level_values("anio")
    recortes = {
        TODO: ancha,
        "sin 2019": ancha[anio != 2019],
        "2013-2018": ancha[anio <= 2018],
        "2019-2025": ancha[anio >= 2019],
    }
    if anios_ajuste:
        recortes["sin años de ajuste uniforme"] = ancha[~anio.isin(anios_ajuste)]
    return recortes
