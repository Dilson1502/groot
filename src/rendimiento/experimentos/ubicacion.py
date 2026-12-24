"""Pregunta 3: ¿sirve la ubicación para elegir dónde sembrar?"""

from collections.abc import Callable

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

PERIODOS = {
    "todo": (2007, config.ANIO_FINAL),
    "viejo": (2007, config.ULTIMO_ANIO_SERIE_VIEJA),
    "nuevo": (config.ULTIMO_ANIO_SERIE_VIEJA + 1, config.ANIO_FINAL),
}
# «viejo → nuevo» es la prueba decisiva: decide con lo sabido y mira lo que pasó después.
_COMBINACIONES = (("todo", "todo"), ("viejo", "viejo"), ("nuevo", "nuevo"), ("viejo", "nuevo"))
_MINIMO_ANIOS = 3
_COORDENADAS = ("lat", "lon", "altitud")
_REPETICIONES = 1000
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
        crear("base: promedio nacional", modelos_base.PromedioEntrenamiento, _COORDENADAS),
        crear(VECINOS, vecinos.VecinosCercanos, _COORDENADAS),
        crear("ridge: coordenadas y altitud", aprendizaje.Ridge, _COORDENADAS),
        crear("lgbm: coordenadas y altitud", aprendizaje.Lgbm, _COORDENADAS),
        crear("lgbm: coordenadas, altitud, aptitud y clima medio", aprendizaje.Lgbm,
              _COORDENADAS + sitio),
    ]


def resumen_ordenamiento(real: np.ndarray, pred: np.ndarray, dep: np.ndarray) -> dict:
    """Mide si la predicción ordena bien los municipios.

    Los intervalos remuestrean departamentos: los municipios vecinos se parecen.
    """
    orden = stats.rankdata(pred, method="average") / len(pred)
    constante = np.ptp(pred) < 1e-12
    posiciones = [np.flatnonzero(dep == d) for d in np.unique(dep)]
    azar = np.random.default_rng(config.SEMILLA)
    muestras = []
    for _ in range(0 if constante else _REPETICIONES):
        elegidos = np.concatenate(
            [posiciones[i] for i in azar.integers(len(posiciones), size=len(posiciones))])
        muestras.append((metricas.r2(real[elegidos], pred[elegidos]),
                         stats.spearmanr(real[elegidos], pred[elegidos])[0]))
    limites = (np.quantile(muestras, [0.025, 0.975], axis=0)
               if muestras else np.full((2, 2), np.nan))
    return {
        "n": len(real), "R2": metricas.r2(real, pred),
        "R2_ic_inf": limites[0, 0], "R2_ic_sup": limites[1, 0],
        "spearman": np.nan if constante else stats.spearmanr(real, pred)[0],
        "spearman_ic_inf": limites[0, 1], "spearman_ic_sup": limites[1, 1],
        "tercio_bajo": np.nan if constante else real[orden <= 1 / 3].mean(),
        "tercio_alto": np.nan if constante else real[orden > 2 / 3].mean(),
    }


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
        x = sitios.reindex(codigos).reset_index(drop=True)
        y_entrena, y_real = conocido.reindex(codigos), real.reindex(codigos)
        salida = []
        for nombre, esquema in (
            (MUNICIPIO_NO_VISTO, esquemas.GruposNuevos(5, partes=10)),
            (DEPARTAMENTO_NO_VISTO, esquemas.GruposNuevos(2, partes=None)),
        ):
            for especificacion in _modelos(columnas):
                pred = np.full(len(codigos), np.nan)
                entradas = x[list(especificacion.columnas)]
                for entrena, prueba in esquema.particiones(filas):
                    entrena = entrena[y_entrena.notna().to_numpy()[entrena]]
                    modelo = especificacion.crear()
                    modelo.ajustar(entradas.iloc[entrena], y_entrena.to_numpy()[entrena])
                    pred[prueba] = modelo.predecir(entradas.iloc[prueba])
                con_real = y_real.notna().to_numpy()
                salida.append({**claves, "esquema": nombre, "modelo": especificacion.nombre,
                               **resumen_ordenamiento(
                                   y_real.to_numpy()[con_real], pred[con_real],
                                   filas["cod"].str[:2].to_numpy()[con_real])})
        if claves["entrena"] != claves["evalua"]:
            # Techo de referencia: cuánto dice el pasado del propio municipio.
            ambos = (y_entrena.notna() & y_real.notna()).to_numpy()
            salida.append({**claves, "esquema": MUNICIPIO_VISTO,
                           "modelo": "el propio municipio antes",
                           **resumen_ordenamiento(
                               y_real.to_numpy()[ambos], y_entrena.to_numpy()[ambos],
                               filas["cod"].str[:2].to_numpy()[ambos])})
        return salida
