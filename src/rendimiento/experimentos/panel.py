"""Separa la señal nacional del clima de la local con efectos fijos."""

import numpy as np
import pandas as pd
from linearmodels import panel as modelos_panel

from rendimiento.datos import variables
from rendimiento.experimentos import aporte_clima
from rendimiento.experimentos import base

_PERMUTACIONES = 300
_ITERACIONES_CENTRADO = 200
_TOLERANCIA = 1e-10


def centrar(valores: np.ndarray, grupos: list[np.ndarray]) -> np.ndarray:
    """Resta las medias de cada grupo; con varios grupos, alterna hasta converger."""
    salida = valores - valores.mean(axis=0)
    codigos = [pd.factorize(g)[0] for g in grupos]
    for _ in range(_ITERACIONES_CENTRADO):
        previo = salida
        for codigo in codigos:
            cuenta = np.bincount(codigo)
            medias = np.stack(
                [np.bincount(codigo, salida[:, j]) / cuenta for j in range(salida.shape[1])],
                axis=1)
            salida = salida - medias[codigo]
        if len(codigos) == 1 or np.abs(salida - previo).max() < _TOLERANCIA:
            break
    return salida


def r2_dentro(y: np.ndarray, x: np.ndarray, grupos: list[np.ndarray]) -> float:
    """Parte de la variación que explica x después de quitar los efectos fijos."""
    centrado = centrar(np.column_stack([y, x]), grupos)
    objetivo, clima = centrado[:, 0], centrado[:, 1:]
    pendientes = np.linalg.lstsq(clima, objetivo, rcond=None)[0]
    return 1 - np.sum((objetivo - clima @ pendientes) ** 2) / np.sum(objetivo**2)


def _coeficientes(tabla: variables.TablaModelado) -> list[dict]:
    """Efecto en t/ha de una desviación estándar de clima.

    Los errores se agrupan por municipio y año: el clima de un año es casi el mismo
    para muchos municipios a la vez.
    """
    columnas = list(aporte_clima.columnas_panel(tabla))
    datos = tabla.filas.set_index(["cod", "anio"])
    salida = []
    for nombre, con_anio in (("municipio", False), ("municipio + año", True)):
        ajuste = modelos_panel.PanelOLS(
            datos["rend"], datos[columnas], entity_effects=True, time_effects=con_anio,
        ).fit(cov_type="clustered", cluster_entity=True, cluster_time=True)
        salida += [
            {"cultivo": tabla.cultivo, "efectos_fijos": nombre, "variable": v,
             "coeficiente": ajuste.params[v], "error_estandar": ajuste.std_errors[v],
             "p_valor": ajuste.pvalues[v]}
            for v in columnas]
    return salida


class PanelNacionalLocal:
    """Compara municipio con municipio + año.

    Con efecto fijo de año solo queda lo que el clima explica entre municipios dentro
    de un mismo año. Como el R² dentro de muestra nunca baja de cero, se compara con
    el que da el clima de años barajados.
    """

    nombre = "panel con efectos fijos"

    def __init__(self, permutaciones: int = _PERMUTACIONES):
        self._permutaciones = permutaciones

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        comparacion, coeficientes = [], []
        for tabla in contexto.tablas.values():
            comparacion += self._comparar(tabla)
            coeficientes += _coeficientes(tabla)
        return {
            "panel_efectos_fijos.csv": pd.DataFrame(comparacion),
            "panel_coeficientes.csv": pd.DataFrame(coeficientes),
        }

    def _comparar(self, tabla: variables.TablaModelado) -> list[dict]:
        columnas = list(aporte_clima.columnas_panel(tabla))
        y = tabla.filas["rend"].to_numpy()
        cod, anio = tabla.filas["cod"].to_numpy(), tabla.filas["anio"].to_numpy()
        efectos = {"municipio": [cod], "municipio + año": [cod, anio]}
        barajadas = [
            aporte_clima.barajar_anios(tabla, semilla)[columnas].to_numpy()
            for semilla in range(self._permutaciones)]
        salida = []
        for nombre, grupos in efectos.items():
            real = r2_dentro(y, tabla.filas[columnas].to_numpy(), grupos)
            azar = np.array([r2_dentro(y, x, grupos) for x in barajadas])
            salida.append({
                "cultivo": tabla.cultivo, "efectos_fijos": nombre, "n": len(y),
                "R2_dentro": real, "R2_barajado_mediana": np.median(azar),
                "R2_barajado_p95": np.quantile(azar, 0.95),
                "p_valor": (1 + np.sum(azar >= real)) / (1 + len(azar)),
            })
        return salida
