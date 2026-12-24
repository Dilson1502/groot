"""Ridge, LightGBM y panel con efectos fijos.

Los hiperparámetros se fijaron antes de mirar ningún resultado de prueba. Las dos
variantes de cada modelo solo sirven para el análisis de sensibilidad.
"""

import dataclasses

import lightgbm
import numpy as np
import pandas as pd
from sklearn import impute
from sklearn import linear_model
from sklearn import pipeline
from sklearn import preprocessing

from rendimiento import config


@dataclasses.dataclass(frozen=True)
class ParametrosLgbm:
    arboles: int = 300
    hojas: int = 15
    minimo_por_hoja: int = 40


ALFA_RIDGE = 10.0
VARIANTES_RIDGE = {"menos regularizado": 1.0, "más regularizado": 300.0}
VARIANTES_LGBM = {
    "más simple": ParametrosLgbm(arboles=150, hojas=7, minimo_por_hoja=80),
    "más complejo": ParametrosLgbm(arboles=600, hojas=31, minimo_por_hoja=20),
}


class Ridge:
    """Regresión ridge con imputación por mediana y variables estandarizadas."""

    def __init__(self, alfa: float = ALFA_RIDGE):
        self._tuberia = pipeline.make_pipeline(
            impute.SimpleImputer(strategy="median", keep_empty_features=True),
            preprocessing.StandardScaler(),
            linear_model.Ridge(alpha=alfa),
        )

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        self._tuberia.fit(x.to_numpy(float), y)

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        return self._tuberia.predict(x.to_numpy(float))


class Lgbm:
    """LightGBM determinista: un hilo por modelo, y el paralelismo va por fuera."""

    def __init__(self, parametros: ParametrosLgbm = ParametrosLgbm()):
        self._modelo = lightgbm.LGBMRegressor(
            n_estimators=parametros.arboles, num_leaves=parametros.hojas,
            min_child_samples=parametros.minimo_por_hoja, learning_rate=0.03, subsample=0.8,
            subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, random_state=config.SEMILLA,
            n_jobs=1, deterministic=True, force_row_wise=True, verbosity=-1,
        )

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        self._modelo.fit(x.to_numpy(float), y)

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        return self._modelo.predict(x.to_numpy(float))


class PanelEfectosFijos:
    """Efecto fijo por municipio más un término lineal de clima.

    Un municipio sin datos de entrenamiento recibe el promedio de los efectos.
    """

    _GRUPO = "cod"

    def __init__(self):
        self._pendientes = np.empty(0)
        self._efectos = pd.Series(dtype=float)

    def ajustar(self, x: pd.DataFrame, y: np.ndarray) -> None:
        clima = self._clima(x)
        grupos = x[self._GRUPO].to_numpy()
        medias_x = clima.groupby(grupos).transform("mean")
        objetivo = pd.Series(y, index=x.index)
        medias_y = objetivo.groupby(grupos).transform("mean")
        self._pendientes = np.linalg.lstsq(
            (clima - medias_x).to_numpy(), (objetivo - medias_y).to_numpy(), rcond=None
        )[0]
        resto = objetivo - clima.to_numpy() @ self._pendientes
        self._efectos = resto.groupby(grupos).mean()

    def predecir(self, x: pd.DataFrame) -> np.ndarray:
        efectos = x[self._GRUPO].map(self._efectos).fillna(self._efectos.mean())
        return efectos.to_numpy() + self._clima(x).to_numpy() @ self._pendientes

    def _clima(self, x: pd.DataFrame) -> pd.DataFrame:
        return x.drop(columns=self._GRUPO).astype(float)
