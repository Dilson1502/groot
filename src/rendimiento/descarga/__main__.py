"""Descarga todas las fuentes: python -m rendimiento.descarga."""

import json
import logging

from rendimiento import config
from rendimiento.descarga import descargador
from rendimiento.descarga import fuentes

_LOG = logging.getLogger(__name__)
ARCHIVO_FALLOS = "fuentes_no_disponibles.json"


def descargar_todo(rutas: config.Rutas) -> None:
    """Completa la carpeta de crudos; lo ya descargado no se repite.

    Raises:
        ErrorDescarga: Si falla una fuente esencial. Las demás solo se anotan.
    """
    rutas.crear()
    cliente = descargador.ClienteHttp()
    ejecutor = descargador.Descargador(rutas.crudos, cliente)
    fallos = {}
    for fuente in fuentes.catalogo(rutas.crudos, cliente):
        try:
            ejecutor.ejecutar(fuente)
        except descargador.ErrorDescarga as error:
            if fuente.esencial:
                raise
            _LOG.warning("%s no está disponible; se sigue sin ella: %s", fuente.nombre, error)
            fallos[fuente.nombre] = str(error)
    (rutas.crudos / ARCHIVO_FALLOS).write_text(
        json.dumps(fallos, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    descargar_todo(config.rutas_por_defecto())
