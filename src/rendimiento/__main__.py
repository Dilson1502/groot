"""Ejecuta todo el pipeline: python -m rendimiento."""

import functools
import logging
import os
import pathlib
import pickle

import pandas as pd

from rendimiento import config
from rendimiento import fases
from rendimiento import preparacion
from rendimiento import salidas
from rendimiento.descarga import __main__ as descarga
from rendimiento.experimentos import aporte_clima
from rendimiento.experimentos import base
from rendimiento.experimentos import otros_datos
from rendimiento.experimentos import panel
from rendimiento.experimentos import ubicacion
from rendimiento.informes import app
from rendimiento.informes import markdown

_LOG = logging.getLogger("rendimiento")

# Cada experimento con los archivos que deja en resultados/.
EXPERIMENTOS: tuple[tuple[base.Experimento, tuple[str, ...]], ...] = (
    (aporte_clima.AporteClima(),
     ("predicciones.parquet", "metricas.csv", "aporte_clima.csv")),
    (aporte_clima.SensibilidadHiperparametros(), ("sensibilidad_hiperparametros.csv",)),
    (aporte_clima.Placebo(), ("placebo_lgbm.csv",)),
    (panel.PanelNacionalLocal(), ("panel_efectos_fijos.csv", "panel_coeficientes.csv")),
    (otros_datos.OtrosDatos(), ("otros_datos.csv",)),
    (otros_datos.ProduccionNacional(), ("aporte_fnc.csv",)),
    (ubicacion.Ubicacion(), ("ubicacion_validacion.csv",)),
)
_AUDITORIA = (
    "registros_excluidos.csv", "auditoria_por_anio.csv", "valores_atipicos.csv",
    "serie_nacional.csv", "eva_vs_fnc.csv")


class Pipeline:
    """Arma las fases del proyecto sobre unas rutas y una versión de los datos."""

    def __init__(self, rutas: config.Rutas, datos: descarga.Descarga):
        self._rutas = rutas
        self._datos = datos
        self._escritor = salidas.EscritorTablas(rutas.resultados)
        self._ruta_preparado = rutas.intermedios / "preparado.pkl"

    def fases(self) -> list[fases.Fase]:
        """Fases posteriores a la descarga, en orden."""
        paquete = pathlib.Path(__file__).parent
        # Una fase vale mientras no cambien ni el código ni los datos de los que sale.
        analisis = f"{fases.huella_codigo(paquete, sin=('informes',))} {self._datos.contenido}"
        completa = f"{fases.huella_codigo(paquete)} {self._datos.contenido} {self._datos.fechas}"
        resultados = self._rutas.resultados
        lista = [fases.Fase(
            "preparación y auditoría",
            (self._ruta_preparado, *(resultados / a for a in _AUDITORIA)),
            self._preparar, analisis)]
        lista += [
            fases.Fase(e.nombre, tuple(resultados / a for a in archivos),
                       functools.partial(self._experimento, e), analisis)
            for e, archivos in EXPERIMENTOS]
        lista += [
            fases.Fase("datos de la app",
                       (self._rutas.app / "municipios.json", self._rutas.app / "meta.json"),
                       self._exportar_app, completa),
            fases.Fase("informe", (self._rutas.informe,), self._informe, completa),
        ]
        return lista

    @functools.cached_property
    def _preparado(self) -> preparacion.Preparado:
        # Archivo propio, escrito por la fase de preparación en esta misma carpeta.
        with self._ruta_preparado.open("rb") as archivo:
            return pickle.load(archivo)

    def _preparar(self) -> None:
        preparado = preparacion.preparar(self._rutas)
        self._escritor.guardar(preparado.auditoria)
        with self._ruta_preparado.open("wb") as archivo:
            pickle.dump(preparado, archivo)

    def _experimento(self, experimento: base.Experimento) -> None:
        self._escritor.guardar(experimento.ejecutar(self._preparado.contexto))

    def _exportar_app(self) -> None:
        app.ExportadorApp(self._rutas).exportar(self._preparado, self._tablas())

    def _informe(self) -> None:
        markdown.escribir(self._rutas, self._tablas())

    def _tablas(self) -> dict[str, pd.DataFrame]:
        """Lee los CSV ya escritos: el informe y la app salen de las mismas cifras."""
        return {
            r.name: pd.read_csv(r, dtype={"cod": str})
            for r in sorted(self._rutas.resultados.glob("*.csv"))}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    rutas = config.rutas_por_defecto()
    datos = descarga.descargar_todo(rutas, descarga.pide_actualizar())
    corredor = fases.Corredor(
        rutas.intermedios / "fases", forzar=os.environ.get("FORZAR", "0") == "1")
    corredor.correr(Pipeline(rutas, datos).fases())
    _LOG.info("Análisis completo")


if __name__ == "__main__":
    main()
