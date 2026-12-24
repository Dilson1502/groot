"""Fases del pipeline: cada una declara sus salidas y se salta si ya está hecha."""

import dataclasses
import hashlib
import json
import logging
import pathlib
import time
from collections.abc import Callable, Sequence

_LOG = logging.getLogger(__name__)


def huella_codigo(carpeta: pathlib.Path, sin: Sequence[str] = ()) -> str:
    """Resume el código para detectar resultados hechos con una versión anterior.

    Args:
        carpeta: Carpeta del paquete.
        sin: Subcarpetas o archivos que no influyen en la fase.
    """
    resumen = hashlib.sha256()
    for archivo in sorted(carpeta.rglob("*.py")):
        relativa = archivo.relative_to(carpeta)
        if relativa.parts[0] not in sin:
            resumen.update(relativa.as_posix().encode())
            resumen.update(archivo.read_bytes().replace(b"\r\n", b"\n"))
    return resumen.hexdigest()


@dataclasses.dataclass(frozen=True)
class Fase:
    """Un paso del pipeline.

    Attributes:
        nombre: Nombre que aparece en el registro.
        salidas: Archivos que la fase deja escritos.
        accion: Trabajo que hace.
        huella: Versión del código con la que son válidas las salidas.
    """

    nombre: str
    salidas: tuple[pathlib.Path, ...]
    accion: Callable[[], None]
    huella: str


class Corredor:
    """Ejecuta fases en orden y recuerda cuáles terminaron."""

    def __init__(self, marcas: pathlib.Path, forzar: bool = False):
        self._marcas = marcas
        self._forzar = forzar

    def correr(self, fases: Sequence[Fase]) -> None:
        """Corre las fases pendientes; si una se repite, también las siguientes."""
        self._marcas.mkdir(parents=True, exist_ok=True)
        repetir = self._forzar
        for fase in fases:
            if not repetir and self._hecha(fase):
                _LOG.info("%s: ya estaba hecha", fase.nombre)
                continue
            repetir = True
            _LOG.info("%s: empieza", fase.nombre)
            inicio = time.monotonic()
            self._marca(fase).unlink(missing_ok=True)
            fase.accion()
            faltan = [s.name for s in fase.salidas if not s.exists()]
            if faltan:
                raise RuntimeError(f"{fase.nombre} terminó sin escribir {faltan}")
            self._marca(fase).write_text(json.dumps({"huella": fase.huella}), encoding="utf-8")
            _LOG.info("%s: lista en %.0f s", fase.nombre, time.monotonic() - inicio)

    def _marca(self, fase: Fase) -> pathlib.Path:
        return self._marcas / f"{fase.nombre.replace(' ', '_')}.json"

    def _hecha(self, fase: Fase) -> bool:
        marca = self._marca(fase)
        if not marca.exists() or not all(s.exists() for s in fase.salidas):
            return False
        return json.loads(marca.read_text(encoding="utf-8"))["huella"] == fase.huella
