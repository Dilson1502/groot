"""Tipos básicos de la descarga: qué se baja y cómo se comprueba."""

import dataclasses
import json
from collections.abc import Callable, Iterable
from typing import Protocol

Validador = Callable[[bytes], bool]


def es_json(contenido: bytes) -> bool:
    """Comprueba que el contenido sea JSON y no un error del servicio."""
    try:
        cuerpo = json.loads(contenido)
    except ValueError:
        return False
    return not (isinstance(cuerpo, dict) and ("errorCode" in cuerpo or "error" in cuerpo))


def es_tiff(contenido: bytes) -> bool:
    return contenido[:4] in (b"II*\x00", b"MM\x00*")


def es_excel(contenido: bytes) -> bool:
    return contenido[:2] == b"PK"


def es_texto(contenido: bytes) -> bool:
    return len(contenido) > 100 and b"<html" not in contenido[:500].lower()


@dataclasses.dataclass(frozen=True)
class Tarea:
    """Un archivo por descargar.

    Attributes:
        destino: Ruta relativa a la carpeta de crudos.
        url: Dirección, o función que la averigua cuando cambia cada mes.
        validador: Decide si lo recibido es utilizable.
        parametros: Parámetros de la consulta.
        actualizable: Si la fuente publica versiones nuevas en la misma dirección.
        vigencia: Parámetros que, si cambian, obligan a pedir de nuevo el archivo.
    """

    destino: str
    url: str | Callable[[], str]
    validador: Validador
    parametros: tuple[tuple[str, str], ...] = ()
    actualizable: bool = False
    vigencia: tuple[str, ...] = ()


class Fuente(Protocol):
    """Una fuente de datos sabe enumerar sus archivos; no sabe descargarlos.

    Si una fuente no esencial falla, el análisis sigue sin ella y el informe lo dice.
    """

    nombre: str
    esencial: bool
    hilos: int
    pausa_s: float

    def tareas(self) -> Iterable[Tarea]:
        """Devuelve los archivos que componen la fuente."""
