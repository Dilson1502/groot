"""Rutas y constantes del proyecto. Ningún otro módulo define rutas propias."""

import dataclasses
import os
import pathlib


@dataclasses.dataclass(frozen=True)
class Rutas:
    """Carpetas del proyecto, derivadas de una sola raíz."""

    raiz: pathlib.Path

    @property
    def crudos(self) -> pathlib.Path:
        return self.raiz / "datos" / "crudos"

    @property
    def intermedios(self) -> pathlib.Path:
        return self.raiz / "datos" / "intermedios"

    @property
    def resultados(self) -> pathlib.Path:
        return self.raiz / "resultados"

    @property
    def app(self) -> pathlib.Path:
        return self.raiz / "app"

    @property
    def informe(self) -> pathlib.Path:
        return self.raiz / "RESULTADOS.md"

    def crear(self) -> None:
        """Crea las carpetas de salida que falten."""
        for carpeta in (self.crudos, self.intermedios, self.resultados, self.app):
            carpeta.mkdir(parents=True, exist_ok=True)


def rutas_por_defecto() -> Rutas:
    """Usa RAIZ_PROYECTO si existe; si no, la raíz del repositorio."""
    raiz = os.environ.get("RAIZ_PROYECTO")
    if raiz:
        return Rutas(pathlib.Path(raiz))
    return Rutas(pathlib.Path(__file__).resolve().parents[2])


CAFE = "CAFE"
CACAO = "CACAO"
CULTIVOS = (CAFE, CACAO)

# El último año no se fija aquí: sale de los datos (`datos.eva.ultimo_anio`).
ANIO_INICIAL_CLIMA = 1991
# Periodo de referencia de las anomalías: anterior a toda la serie de las EVA.
REFERENCIA_CLIMA = (1991, 2006)
PRIMER_ANIO_PRUEBA = 2013
ULTIMO_ANIO_SERIE_VIEJA = 2018

RENDIMIENTO_MAXIMO_T_HA = 3.0
SEMILLA = 20240501
# Se deja un núcleo libre para no bloquear el equipo.
PROCESOS = max(1, (os.cpu_count() or 2) - 1)
