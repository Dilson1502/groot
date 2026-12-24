"""Ejecuta todo el pipeline: python -m rendimiento."""

import argparse
import logging
import time

from rendimiento import config
from rendimiento import preparacion
from rendimiento import salidas
from rendimiento.descarga import __main__ as descarga
from rendimiento.experimentos import aporte_clima
from rendimiento.experimentos import otros_datos
from rendimiento.experimentos import panel
from rendimiento.experimentos import ubicacion
from rendimiento.informes import app
from rendimiento.informes import markdown

_LOG = logging.getLogger("rendimiento")

EXPERIMENTOS = (
    aporte_clima.AporteClima(),
    aporte_clima.SensibilidadHiperparametros(),
    aporte_clima.Placebo(),
    panel.PanelNacionalLocal(),
    otros_datos.OtrosDatos(),
    otros_datos.ProduccionNacional(),
    ubicacion.Ubicacion(),
)


def ejecutar(rutas: config.Rutas, descargar: bool = True) -> None:
    """Descarga, audita, modela, exporta la app y escribe el informe."""
    rutas.crear()
    if descargar:
        descarga.descargar_todo(rutas)
    _LOG.info("Preparación y auditoría")
    preparado = preparacion.preparar(rutas)
    escritor = salidas.EscritorTablas(rutas.resultados)
    escritor.guardar(preparado.auditoria)
    tablas = dict(preparado.auditoria)
    for experimento in EXPERIMENTOS:
        inicio = time.monotonic()
        nuevas = experimento.ejecutar(preparado.contexto)
        escritor.guardar(nuevas)
        tablas |= nuevas
        _LOG.info("%s: %.0f s", experimento.nombre, time.monotonic() - inicio)
    app.ExportadorApp(rutas).exportar(preparado, tablas["ubicacion_validacion.csv"])
    markdown.escribir(rutas.informe, tablas)
    _LOG.info("Terminado: %s", rutas.informe.name)


def main() -> None:
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument(
        "--sin-descarga", action="store_true", help="usa solo los crudos ya guardados")
    argumentos = analizador.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    ejecutar(config.rutas_por_defecto(), descargar=not argumentos.sin_descarga)


if __name__ == "__main__":
    main()
