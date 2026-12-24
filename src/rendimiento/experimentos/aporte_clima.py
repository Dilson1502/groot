"""Pregunta 1: ¿cuánto aporta el clima por encima del historial del municipio?"""

import joblib
import numpy as np
import pandas as pd

from rendimiento import config
from rendimiento.datos import variables
from rendimiento.experimentos import base
from rendimiento.modelos import aprendizaje
from rendimiento.modelos import base as modelos_base
from rendimiento.validacion import esquemas
from rendimiento.validacion import evaluador
from rendimiento.validacion import metricas

ANIO_ANTERIOR = "base: año anterior"
PROMEDIO = "base: promedio histórico"
PROMEDIO_ENTRENAMIENTO = "base: promedio de entrenamiento"
RIDGE_H = "ridge: historial"
RIDGE_HC = "ridge: historial+clima"
LGBM_H = "lgbm: historial"
LGBM_HCE = "lgbm: historial+clima+ENSO"
LGBM_C = "lgbm: solo clima"
PANEL = "panel EF + clima"
RIDGE_U = "ridge: ubicación"
RIDGE_UC = "ridge: ubicación+clima"
LGBM_U = "lgbm: ubicación"
LGBM_UC = "lgbm: ubicación+clima+ENSO"

# El panel usa pocas variables: con efectos fijos y pocos años, 21 serían redundantes.
_VARIABLES_PANEL = ("PRECTOTCORR", "T2M", "ALLSKY_SFC_SW_DWN")
_REPETICIONES_PLACEBO = 30

_COMPARACIONES = {
    esquemas.ANIOS_FUTUROS: ((RIDGE_H, RIDGE_HC), (LGBM_H, LGBM_HCE)),
    esquemas.MUNICIPIO_CON_HISTORIAL: ((RIDGE_H, RIDGE_HC), (LGBM_H, LGBM_HCE)),
    esquemas.DEPARTAMENTO_CON_HISTORIAL: ((RIDGE_H, RIDGE_HC), (LGBM_H, LGBM_HCE)),
    esquemas.MUNICIPIO_SIN_HISTORIAL: ((RIDGE_U, RIDGE_UC), (LGBM_U, LGBM_UC)),
    esquemas.DEPARTAMENTO_SIN_HISTORIAL: ((RIDGE_U, RIDGE_UC), (LGBM_U, LGBM_UC)),
}


def columnas_panel(tabla: variables.TablaModelado) -> tuple[str, ...]:
    """Lluvia, temperatura y radiación de cada fase."""
    return tuple(
        c for c in tabla.bloques["clima"] if c.rsplit("_", 1)[0] in _VARIABLES_PANEL
    )


def modelos_con_historial(
    tabla: variables.TablaModelado, crear_ridge=aprendizaje.Ridge, crear_lgbm=aprendizaje.Lgbm
) -> list[modelos_base.Especificacion]:
    """Los cuatro modelos que miden el aporte del clima sobre el historial."""
    historial = tabla.columnas("historial")
    return [
        modelos_base.Especificacion(RIDGE_H, crear_ridge, historial),
        modelos_base.Especificacion(RIDGE_HC, crear_ridge, tabla.columnas("historial", "clima")),
        modelos_base.Especificacion(LGBM_H, crear_lgbm, historial),
        modelos_base.Especificacion(
            LGBM_HCE, crear_lgbm, tabla.columnas("historial", "clima", "enso")),
    ]


def _lineas_base() -> list[modelos_base.Especificacion]:
    return [
        modelos_base.Especificacion(
            ANIO_ANTERIOR, lambda: modelos_base.Columna("lag1"), ("lag1",)),
        modelos_base.Especificacion(
            PROMEDIO, lambda: modelos_base.Columna("media_hist"), ("media_hist",)),
    ]


def _solo_clima(tabla: variables.TablaModelado) -> modelos_base.Especificacion:
    return modelos_base.Especificacion(
        LGBM_C, aprendizaje.Lgbm, tabla.columnas("clima", "climatologia", "enso"))


def _modelos_sin_historial(
    tabla: variables.TablaModelado,
) -> list[modelos_base.Especificacion]:
    ubicacion = tabla.columnas("ubicacion")
    con_clima = tabla.columnas("ubicacion", "clima")
    return [
        modelos_base.Especificacion(
            PROMEDIO_ENTRENAMIENTO, modelos_base.PromedioEntrenamiento, ubicacion),
        modelos_base.Especificacion(RIDGE_U, aprendizaje.Ridge, ubicacion),
        modelos_base.Especificacion(RIDGE_UC, aprendizaje.Ridge, con_clima),
        modelos_base.Especificacion(LGBM_U, aprendizaje.Lgbm, ubicacion),
        modelos_base.Especificacion(
            LGBM_UC, aprendizaje.Lgbm, tabla.columnas("ubicacion", "clima", "enso")),
        _solo_clima(tabla),
    ]


class AporteClima:
    """Predicciones de todos los esquemas y aporte del clima en cada uno."""

    nombre = "aporte del clima"

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        predicciones, aportes = [], []
        for cultivo, tabla in contexto.tablas.items():
            ajuste = contexto.anios_ajuste[cultivo]
            for nombre, (esquema, modelos) in self._plan(tabla).items():
                salida = evaluador.predecir(tabla.filas, esquema, modelos)
                predicciones.append(salida.assign(esquema=nombre))
                if nombre in _COMPARACIONES:
                    ancha = evaluador.en_columnas(salida)
                    aportes += self._aportes(cultivo, nombre, ancha, ajuste)
            aportes += self._reentrenado(cultivo, tabla, ajuste)
        todas = pd.concat(predicciones, ignore_index=True)
        orden = ["cultivo", "cod", "anio", "rend", "lag1", "esquema", "modelo", "pred"]
        return {
            "predicciones.parquet": todas[orden],
            "metricas.csv": self._metricas(todas),
            "aporte_clima.csv": pd.DataFrame(aportes),
        }

    @staticmethod
    def _plan(tabla: variables.TablaModelado):
        """Qué modelos se evalúan en cada esquema."""
        con_historial = modelos_con_historial(tabla)
        panel = modelos_base.Especificacion(
            PANEL, aprendizaje.PanelEfectosFijos, ("cod", *columnas_panel(tabla)))
        sin_historial = _modelos_sin_historial(tabla)
        municipios, departamentos = (
            esquemas.GruposNuevos(5, partes=5), esquemas.GruposNuevos(2, partes=None))
        return {
            esquemas.ANIOS_FUTUROS: (
                esquemas.AniosFuturos(),
                [*_lineas_base(), *con_historial, _solo_clima(tabla), panel]),
            esquemas.MUNICIPIO_CON_HISTORIAL: (municipios, [*_lineas_base(), *con_historial]),
            esquemas.MUNICIPIO_SIN_HISTORIAL: (municipios, sin_historial),
            esquemas.DEPARTAMENTO_CON_HISTORIAL: (
                departamentos, [*_lineas_base(), *con_historial]),
            esquemas.DEPARTAMENTO_SIN_HISTORIAL: (departamentos, sin_historial),
            esquemas.ALEATORIA: (
                esquemas.Aleatoria(), [*_lineas_base(), *con_historial, _solo_clima(tabla)]),
        }

    @staticmethod
    def _aportes(
        cultivo: str, esquema: str, ancha: pd.DataFrame, ajuste: tuple[int, ...]
    ) -> list[dict]:
        recortes = {base.TODO: ancha}
        if esquema == esquemas.ANIOS_FUTUROS:
            recortes = base.subconjuntos(ancha, ajuste)
        return [
            {"cultivo": cultivo, "esquema": esquema, "subconjunto": recorte, "sin": sin,
             "con": con, **base.fila_aporte(filas, sin, con)}
            for recorte, filas in recortes.items()
            for sin, con in _COMPARACIONES[esquema]
        ]

    def _reentrenado(
        self, cultivo: str, tabla: variables.TablaModelado, ajuste: tuple[int, ...]
    ) -> list[dict]:
        """Repite años futuros quitando los años dudosos también del entrenamiento."""
        filas = []
        primero = config.ULTIMO_ANIO_SERIE_VIEJA + 1
        casos = {f"sin {primero} (reentrenado)": (primero,)}
        if ajuste:
            casos["sin años de ajuste uniforme (reentrenado)"] = ajuste
        for nombre, fuera in casos.items():
            recorte = tabla.con_filas(tabla.filas[~tabla.filas["anio"].isin(fuera)])
            ancha = evaluador.en_columnas(evaluador.predecir(
                recorte.filas, esquemas.AniosFuturos(), modelos_con_historial(recorte)))
            filas += [
                {"cultivo": cultivo, "esquema": esquemas.ANIOS_FUTUROS, "subconjunto": nombre,
                 "sin": sin, "con": con, **base.fila_aporte(ancha, sin, con)}
                for sin, con in _COMPARACIONES[esquemas.ANIOS_FUTUROS]
            ]
        return filas

    @staticmethod
    def _metricas(predicciones: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame([
            {"esquema": e, "cultivo": c, "modelo": m,
             **metricas.resumen(g["rend"].to_numpy(), g["pred"].to_numpy())}
            for (e, c, m), g in predicciones.groupby(
                ["esquema", "cultivo", "modelo"], sort=False)
        ])


class SensibilidadHiperparametros:
    """Aporte del clima con dos variantes de cada modelo."""

    nombre = "sensibilidad a los hiperparámetros"

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        filas = []
        for cultivo, tabla in contexto.tablas.items():
            variantes = zip(
                aprendizaje.VARIANTES_RIDGE.items(), aprendizaje.VARIANTES_LGBM.items())
            for (nombre_ridge, alfa), (nombre_lgbm, parametros) in variantes:
                modelos = modelos_con_historial(
                    tabla,
                    crear_ridge=lambda alfa=alfa: aprendizaje.Ridge(alfa),
                    crear_lgbm=lambda parametros=parametros: aprendizaje.Lgbm(parametros),
                )
                ancha = evaluador.en_columnas(
                    evaluador.predecir(tabla.filas, esquemas.AniosFuturos(), modelos))
                for variante, sin, con in (
                    (nombre_ridge, RIDGE_H, RIDGE_HC), (nombre_lgbm, LGBM_H, LGBM_HCE)):
                    filas.append({"cultivo": cultivo, "variante": variante, "sin": sin,
                                  "con": con, **base.fila_aporte(ancha, sin, con)})
        return {"sensibilidad_hiperparametros.csv": pd.DataFrame(filas)}


def barajar_anios(tabla: variables.TablaModelado, semilla: int) -> pd.DataFrame:
    """Asigna a cada año el clima de otro año, igual para todos los municipios.

    Mover años completos conserva la estructura espacial del clima y rompe solo su
    relación con el rendimiento de ese año.
    """
    anios = np.sort(tabla.filas["anio"].unique())
    otro = dict(zip(anios, np.random.default_rng(semilla).permutation(anios)))
    claves = pd.MultiIndex.from_arrays([tabla.filas["cod"], tabla.filas["anio"].map(otro)])
    salida = tabla.filas.copy()
    columnas = list(tabla.clima_anual.columns)
    salida[columnas] = tabla.clima_anual.reindex(claves).to_numpy()
    return salida


def _r2_anios_futuros(filas: pd.DataFrame, columnas: tuple[str, ...]) -> float:
    reales, predichos = [], []
    for entrena, prueba in esquemas.AniosFuturos().particiones(filas):
        modelo = aprendizaje.Lgbm()
        modelo.ajustar(filas.iloc[entrena][list(columnas)], filas["rend"].to_numpy()[entrena])
        predichos.append(modelo.predecir(filas.iloc[prueba][list(columnas)]))
        reales.append(filas["rend"].to_numpy()[prueba])
    return metricas.r2(np.concatenate(reales), np.concatenate(predichos))


class Placebo:
    """Repite el modelo con el clima de años barajados."""

    nombre = "placebo"

    def __init__(self, repeticiones: int = _REPETICIONES_PLACEBO):
        self._repeticiones = repeticiones

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        filas = []
        for cultivo, tabla in contexto.tablas.items():
            columnas = tabla.columnas("historial", "clima", "enso")
            versiones = [tabla.filas] + [
                barajar_anios(tabla, semilla) for semilla in range(self._repeticiones)]
            valores = joblib.Parallel(n_jobs=config.PROCESOS)(
                joblib.delayed(_r2_anios_futuros)(v, columnas) for v in versiones)
            semillas = pd.array([None, *range(self._repeticiones)], dtype="Int64")
            filas.append(pd.DataFrame({"cultivo": cultivo, "semilla": semillas, "R2": valores}))
        return {"placebo_lgbm.csv": pd.concat(filas, ignore_index=True)}
