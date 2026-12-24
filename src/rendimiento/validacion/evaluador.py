"""Ajusta y evalúa modelos sobre las particiones de un esquema."""

from collections.abc import Sequence

import joblib
import numpy as np
import pandas as pd

from rendimiento import config
from rendimiento.modelos import base
from rendimiento.validacion import esquemas


def _ajustar_y_predecir(
    especificacion: base.Especificacion, filas: pd.DataFrame, particion: esquemas.Particion
) -> pd.DataFrame:
    entrena, prueba = particion
    columnas = list(especificacion.columnas)
    modelo = especificacion.crear()
    modelo.ajustar(filas.iloc[entrena][columnas], filas["rend"].to_numpy()[entrena])
    salida = filas.iloc[prueba][["cultivo", "cod", "anio", "rend", "lag1"]].copy()
    salida["modelo"] = especificacion.nombre
    salida["pred"] = modelo.predecir(filas.iloc[prueba][columnas])
    return salida


def predecir(
    filas: pd.DataFrame, esquema: esquemas.Esquema,
    especificaciones: Sequence[base.Especificacion],
) -> pd.DataFrame:
    """Predicciones fuera de muestra de cada modelo, en las mismas filas.

    Raises:
        ValueError: Si algún modelo deja filas sin predicción.
    """
    particiones = list(esquema.particiones(filas))
    partes = joblib.Parallel(n_jobs=config.PROCESOS)(
        joblib.delayed(_ajustar_y_predecir)(especificacion, filas, particion)
        for especificacion in especificaciones
        for particion in particiones
    )
    salida = pd.concat(partes, ignore_index=True)
    if not np.isfinite(salida["pred"]).all():
        raise ValueError("Hay modelos con predicciones faltantes")
    return salida


def en_columnas(predicciones: pd.DataFrame) -> pd.DataFrame:
    """Pasa las predicciones a una columna por modelo, con cod y anio en el índice."""
    ancha = predicciones.pivot(index=["cod", "anio"], columns="modelo", values="pred")
    real = predicciones.drop_duplicates(["cod", "anio"]).set_index(["cod", "anio"])["rend"]
    ancha["real"] = real
    return ancha
