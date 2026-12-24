"""Descarga todas las fuentes: python -m rendimiento.descarga."""

import dataclasses
import json
import logging
import os

from rendimiento import config
from rendimiento.descarga import descargador
from rendimiento.descarga import fuentes

_LOG = logging.getLogger(__name__)
ARCHIVO_FALLOS = "fuentes_no_disponibles.json"
ARCHIVO_SIN_ACTUALIZAR = "fuentes_sin_actualizar.json"


@dataclasses.dataclass(frozen=True)
class Descarga:
    """Versión de los datos con que se trabaja.

    Attributes:
        contenido: Cambia si cambia algún dato; decide si se repite el análisis.
        fechas: Cambia con cada descarga; decide si se reescriben app e informe.
    """

    contenido: str
    fechas: str


def descargar_todo(rutas: config.Rutas, actualizar: bool = False) -> Descarga:
    """Completa la carpeta de crudos; lo ya descargado no se repite.

    Args:
        rutas: Carpetas del proyecto.
        actualizar: Vuelve a pedir las fuentes que publican versiones nuevas.

    Raises:
        ErrorDescarga: Si falla una fuente esencial. Las demás solo se anotan.
    """
    rutas.crear()
    cliente = descargador.ClienteHttp()
    ejecutor = descargador.Descargador(rutas.crudos, cliente, actualizar)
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
    (rutas.crudos / ARCHIVO_SIN_ACTUALIZAR).write_text(
        json.dumps(ejecutor.sin_actualizar, ensure_ascii=False, indent=1), encoding="utf-8")
    return Descarga(ejecutor.huella(), ejecutor.fechas())


def pide_actualizar() -> bool:
    """Lee ACTUALIZAR del entorno."""
    return os.environ.get("ACTUALIZAR", "0") == "1"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    descargar_todo(config.rutas_por_defecto(), pide_actualizar())
