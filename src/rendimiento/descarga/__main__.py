"""Descarga todas las fuentes: python -m rendimiento.descarga."""

import logging

from rendimiento import config
from rendimiento.descarga import descargador
from rendimiento.descarga import fuentes


def descargar_todo(rutas: config.Rutas) -> None:
    """Completa la carpeta de crudos; lo ya descargado no se repite."""
    rutas.crear()
    cliente = descargador.ClienteHttp()
    ejecutor = descargador.Descargador(rutas.crudos, cliente)
    for fuente in fuentes.catalogo(rutas.crudos, cliente):
        ejecutor.ejecutar(fuente)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    descargar_todo(config.rutas_por_defecto())
