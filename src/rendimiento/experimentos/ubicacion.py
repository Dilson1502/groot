"""Pregunta 3: ¿sirve la ubicación para elegir dónde sembrar?"""

from collections.abc import Callable

import joblib
import numpy as np
import pandas as pd
from scipy import stats

from rendimiento import auditoria
from rendimiento import config
from rendimiento.experimentos import base
from rendimiento.modelos import aprendizaje
from rendimiento.modelos import base as modelos_base
from rendimiento.modelos import vecinos
from rendimiento.validacion import esquemas
from rendimiento.validacion import metricas

# Años que abarca cada periodo. «todo» y «nuevo» llegan hasta el último año disponible.
PERIODOS = {
    "todo": (0, np.inf),
    "viejo": (0, config.ULTIMO_ANIO_SERIE_VIEJA),
    "nuevo": (config.ULTIMO_ANIO_SERIE_VIEJA + 1, np.inf),
}
# «viejo → nuevo» es la prueba decisiva: decide con lo sabido y mira lo que pasó después.
_COMBINACIONES = (("todo", "todo"), ("viejo", "viejo"), ("nuevo", "nuevo"), ("viejo", "nuevo"))
_MINIMO_ANIOS = 3
_COORDENADAS = ("lat", "lon", "altitud")
_REPETICIONES = 2000
_BASE = "base: promedio nacional"
MUNICIPIO_NO_VISTO = "municipio no visto"
DEPARTAMENTO_NO_VISTO = "departamento no visto"
MUNICIPIO_VISTO = "municipio ya conocido"
VECINOS = "vecinos (10 más cercanos)"


def rendimiento_relativo(validos: pd.DataFrame) -> pd.DataFrame:
    """Rendimiento dividido por el nacional de cada año (1 = promedio del país)."""
    nacional = auditoria.serie_nacional(validos).set_index(["cultivo", "anio"])["rend_nacional"]
    claves = pd.MultiIndex.from_frame(validos[["cultivo", "anio"]])
    return validos.assign(relativo=validos["rend"].to_numpy() / nacional.reindex(claves).to_numpy())


def promedio_por_municipio(relativo: pd.DataFrame, cultivo: str, periodo: str) -> pd.Series:
    """Promedio del rendimiento relativo de los municipios con datos suficientes."""
    desde, hasta = PERIODOS[periodo]
    datos = relativo[(relativo["cultivo"] == cultivo) & relativo["anio"].between(desde, hasta)]
    grupos = datos.groupby("cod")["relativo"]
    return grupos.mean()[grupos.size() >= _MINIMO_ANIOS]


def _modelos(sitio: tuple[str, ...]) -> list[modelos_base.Especificacion]:
    crear: Callable = modelos_base.Especificacion
    return [
        crear(_BASE, modelos_base.PromedioEntrenamiento, _COORDENADAS),
        crear(VECINOS, vecinos.VecinosCercanos, _COORDENADAS),
        crear("ridge: coordenadas y altitud", aprendizaje.Ridge, _COORDENADAS),
        crear("lgbm: coordenadas y altitud", aprendizaje.Lgbm, _COORDENADAS),
        crear("lgbm: coordenadas, altitud, aptitud y clima medio", aprendizaje.Lgbm,
              _COORDENADAS + sitio),
    ]


def resumen_ordenamiento(
    real: np.ndarray, pred: np.ndarray, dep: np.ndarray, ordena: bool = True
) -> dict[str, float]:
    """Mide si la predicción acierta el nivel (R²) y el orden (Spearman y tercios).

    Los intervalos remuestrean departamentos completos, porque los municipios vecinos se
    parecen. Los rangos de Spearman se calculan una sola vez, con todos los municipios.

    Args:
        real: Rendimiento relativo observado.
        pred: Rendimiento relativo predicho.
        dep: Departamento de cada municipio.
        ordena: Falso para una línea base constante, que no ordena nada.
    """
    rango_real, rango_pred = stats.rankdata(real), stats.rankdata(pred)
    grupos, nombres = pd.factorize(dep)

    def por_dep(valores: np.ndarray) -> np.ndarray:
        return np.bincount(grupos, valores, minlength=len(nombres))

    n_deps = len(nombres)
    veces = np.random.default_rng(config.SEMILLA).multinomial(
        n_deps, np.full(n_deps, 1 / n_deps), size=_REPETICIONES)
    n = veces @ por_dep(np.ones(len(real)))

    def covarianza(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return veces @ por_dep(a * b) - (veces @ por_dep(a)) * (veces @ por_dep(b)) / n

    r2 = 1 - (veces @ por_dep((real - pred) ** 2)) / covarianza(real, real)
    salida = {"n": len(real), "R2": metricas.r2(real, pred)}
    salida["R2_ic_inf"], salida["R2_ic_sup"] = np.quantile(r2, [0.025, 0.975])
    if not ordena:
        return salida
    rho = covarianza(rango_real, rango_pred) / np.sqrt(
        covarianza(rango_real, rango_real) * covarianza(rango_pred, rango_pred))
    salida["spearman"] = np.corrcoef(rango_real, rango_pred)[0, 1]
    salida["spearman_ic_inf"], salida["spearman_ic_sup"] = np.quantile(rho, [0.025, 0.975])
    bajo, alto = (rango_pred <= len(real) / 3), (rango_pred > 2 * len(real) / 3)
    real_alto = rango_real > 2 * len(real) / 3
    salida["tercio_bajo"], salida["tercio_alto"] = real[bajo].mean(), real[alto].mean()
    # Al azar, un tercio de los municipios señalados como altos lo sería.
    salida["pct_alto_acertado"] = 100 * real_alto[alto].mean()
    return salida


def _fuera_de_muestra(
    especificacion: modelos_base.Especificacion, x: pd.DataFrame, y: np.ndarray,
    particiones: list[esquemas.Particion],
) -> np.ndarray:
    """Predice cada municipio con un modelo que no lo vio en el entrenamiento."""
    entradas, pred = x[list(especificacion.columnas)], np.full(len(x), np.nan)
    for entrena, prueba in particiones:
        entrena = entrena[np.isfinite(y[entrena])]
        modelo = especificacion.crear()
        modelo.ajustar(entradas.iloc[entrena], y[entrena])
        pred[prueba] = modelo.predecir(entradas.iloc[prueba])
    return pred


class Ubicacion:
    """Predice el rendimiento relativo de largo plazo en lugares no vistos."""

    nombre = "ubicación"

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        relativo = rendimiento_relativo(contexto.validos)
        filas = []
        for cultivo in contexto.tablas:
            sitios, columnas = self._sitios(contexto, cultivo)
            for entrena, evalua in _COMBINACIONES:
                conocido = promedio_por_municipio(relativo, cultivo, entrena)
                real = promedio_por_municipio(relativo, cultivo, evalua)
                claves = {"cultivo": cultivo, "entrena": entrena, "evalua": evalua}
                filas += self._evaluar(claves, conocido, real, sitios, columnas)
        return {"ubicacion_validacion.csv": pd.DataFrame(filas)}

    @staticmethod
    def _sitios(contexto: base.Contexto, cultivo: str) -> tuple[pd.DataFrame, tuple[str, ...]]:
        sitios = contexto.municipios.set_index("cod")[list(_COORDENADAS)]
        tabla = contexto.tablas[cultivo]
        niveles = list(tabla.bloques["climatologia"])
        clima = tabla.filas.drop_duplicates("cod").set_index("cod")[niveles]
        aptitud = contexto.aptitud[cultivo]
        return sitios.join(aptitud).join(clima), (*aptitud.columns, *niveles)

    @staticmethod
    def _evaluar(
        claves: dict, conocido: pd.Series, real: pd.Series, sitios: pd.DataFrame,
        columnas: tuple[str, ...],
    ) -> list[dict]:
        codigos = np.sort(conocido.index.union(real.index))
        filas = pd.DataFrame({"cod": codigos})
        dep = filas["cod"].str[:2].to_numpy()
        x = sitios.reindex(codigos).reset_index(drop=True)
        y_entrena, y_real = (s.reindex(codigos).to_numpy() for s in (conocido, real))
        con_real = np.isfinite(y_real)
        modelos = _modelos(columnas)
        salida = []
        for nombre, esquema in (
            (MUNICIPIO_NO_VISTO, esquemas.GruposNuevos(5, partes=10)),
            (DEPARTAMENTO_NO_VISTO, esquemas.GruposNuevos(2, partes=None)),
        ):
            particiones = list(esquema.particiones(filas))
            predicciones = joblib.Parallel(n_jobs=config.PROCESOS)(
                joblib.delayed(_fuera_de_muestra)(m, x, y_entrena, particiones) for m in modelos)
            for especificacion, pred in zip(modelos, predicciones):
                salida.append({
                    **claves, "esquema": nombre, "modelo": especificacion.nombre,
                    **resumen_ordenamiento(y_real[con_real], pred[con_real], dep[con_real],
                                           ordena=especificacion.nombre != _BASE)})
        if claves["entrena"] != claves["evalua"]:
            # Techo de referencia: cuánto dice el pasado del propio municipio.
            ambos = np.isfinite(y_entrena) & con_real
            salida.append({
                **claves, "esquema": MUNICIPIO_VISTO, "modelo": "el propio municipio antes",
                **resumen_ordenamiento(y_real[ambos], y_entrena[ambos], dep[ambos])})
        return salida
