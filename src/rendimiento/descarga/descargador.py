"""Ejecuta tareas de descarga con reintentos, reanudación y registro de fechas."""

import concurrent.futures
import datetime
import hashlib
import json
import logging
import pathlib
import threading
import time
from collections.abc import Sequence

import requests

from rendimiento.descarga import tipos

_LOG = logging.getLogger(__name__)
_MAXIMO_EN_PARALELO = 5
# Una versión nueva mucho más pequeña suele ser una respuesta incompleta.
_MINIMO_FRENTE_A_ANTERIOR = 0.7


class ErrorDescarga(RuntimeError):
    """La fuente no entregó contenido válido tras todos los reintentos."""


class ClienteHttp:
    """Peticiones GET con reintentos y espera creciente."""

    def __init__(self, intentos: int = 5, espera_s: float = 2.0, limite_s: float = 60.0):
        self._intentos = intentos
        self._espera_s = espera_s
        self._limite_s = limite_s
        self._local = threading.local()

    def _sesion(self) -> requests.Session:
        if not hasattr(self._local, "sesion"):
            self._local.sesion = requests.Session()
            self._local.sesion.headers["User-Agent"] = "python-requests (analisis agricola)"
        return self._local.sesion

    def obtener(self, url: str, parametros=(), validador: tipos.Validador = bool) -> bytes:
        """Descarga una dirección y comprueba su contenido.

        Raises:
            ErrorDescarga: Si ningún intento entrega contenido válido.
        """
        motivo = ""
        for intento in range(self._intentos):
            if intento:
                time.sleep(self._espera_s * 2 ** (intento - 1))
            try:
                respuesta = self._sesion().get(url, params=parametros, timeout=(15, self._limite_s))
            except requests.RequestException as error:
                motivo = type(error).__name__
                continue
            if respuesta.status_code == 200 and validador(respuesta.content):
                return respuesta.content
            motivo = f"HTTP {respuesta.status_code}"
            if respuesta.status_code in (400, 401, 403, 404):
                break
        raise ErrorDescarga(f"{url}: {motivo or 'contenido no válido'}")


class Descargador:
    """Guarda cada tarea una sola vez y anota cuándo se descargó.

    Args:
        carpeta: Carpeta de los crudos.
        cliente: Cliente HTTP.
        actualizar: Si es verdadero, vuelve a pedir las tareas actualizables. Si una
            falla o llega recortada, se conserva la copia anterior.
    """

    def __init__(self, carpeta: pathlib.Path, cliente: ClienteHttp, actualizar: bool = False):
        self._carpeta = carpeta
        self._cliente = cliente
        self._actualizar = actualizar
        self.sin_actualizar: dict[str, str] = {}
        self._ruta_registro = carpeta / "registro_descargas.json"
        self._registro = {}
        if self._ruta_registro.exists():
            self._registro = json.loads(self._ruta_registro.read_text(encoding="utf-8"))
        self._candado = threading.Lock()

    def ejecutar(self, fuente: tipos.Fuente) -> None:
        """Descarga lo que falte de una fuente.

        Raises:
            ErrorDescarga: Si queda algún archivo sin descargar.
        """
        pendientes = [t for t in fuente.tareas() if self._pendiente(t)]
        if not pendientes:
            _LOG.info("%s: completo", fuente.nombre)
            return
        _LOG.info("%s: %d archivos por descargar", fuente.nombre, len(pendientes))
        fallos = self._en_paralelo(fuente, pendientes)
        self._guardar_registro()
        if fallos:
            raise ErrorDescarga(f"{fuente.nombre}: {len(fallos)} fallos; primero: {fallos[0]}")

    def huella(self) -> str:
        """Resume el contenido descargado: cambia solo si cambian los datos."""
        partes = [f"{d}:{v['sha256']}" for d, v in sorted(self._registro.items())]
        return hashlib.sha256("\n".join(partes).encode()).hexdigest()

    def fechas(self) -> str:
        """Resume cuándo se descargó cada archivo."""
        partes = [f"{d}:{v['fecha']}" for d, v in sorted(self._registro.items())]
        return hashlib.sha256("\n".join(partes).encode()).hexdigest()

    def _pendiente(self, tarea: tipos.Tarea) -> bool:
        return not self._utilizable(tarea) or (self._actualizar and tarea.actualizable)

    def _utilizable(self, tarea: tipos.Tarea) -> bool:
        """Indica si la copia guardada existe y responde a la consulta actual."""
        if not (self._carpeta / tarea.destino).exists():
            return False
        guardados = self._registro.get(tarea.destino, {}).get("parametros", {})
        actuales = dict(tarea.parametros)
        return all(guardados.get(p, actuales[p]) == actuales[p] for p in tarea.vigencia)

    def _en_paralelo(self, fuente: tipos.Fuente, pendientes: Sequence[tipos.Tarea]) -> list:
        fallos = []
        hilos = min(fuente.hilos, _MAXIMO_EN_PARALELO)
        with concurrent.futures.ThreadPoolExecutor(hilos) as grupo:
            futuros = [grupo.submit(self._descargar, t, fuente.pausa_s) for t in pendientes]
            for i, futuro in enumerate(concurrent.futures.as_completed(futuros), 1):
                if futuro.exception():
                    fallos.append(futuro.exception())
                if i % 100 == 0:
                    _LOG.info("%s: %d/%d", fuente.nombre, i, len(pendientes))
                    self._guardar_registro()
        return fallos

    def _descargar(self, tarea: tipos.Tarea, pausa_s: float) -> None:
        try:
            self._guardar(tarea, *self._pedir(tarea))
        except ErrorDescarga as error:
            if not self._utilizable(tarea):
                raise
            _LOG.warning("%s: se conserva la copia anterior (%s)", tarea.destino, error)
            with self._candado:
                self.sin_actualizar[tarea.destino] = str(error)
        time.sleep(pausa_s)

    def _pedir(self, tarea: tipos.Tarea) -> tuple[str, bytes]:
        """Devuelve la dirección y el contenido, si no llega recortado."""
        url = tarea.url() if callable(tarea.url) else tarea.url
        contenido = self._cliente.obtener(url, tarea.parametros, tarea.validador)
        destino = self._carpeta / tarea.destino
        if self._utilizable(tarea):
            anterior = destino.stat().st_size
            if len(contenido) < _MINIMO_FRENTE_A_ANTERIOR * anterior:
                raise ErrorDescarga(f"{url}: llegó recortado, {len(contenido)} de {anterior} bytes")
        return url, contenido

    def _guardar(self, tarea: tipos.Tarea, url: str, contenido: bytes) -> None:
        destino = self._carpeta / tarea.destino
        destino.parent.mkdir(parents=True, exist_ok=True)
        # Se escribe aparte y se renombra: un corte no deja archivos a medias.
        parcial = destino.with_name(destino.name + ".parcial")
        parcial.write_bytes(contenido)
        parcial.replace(destino)
        with self._candado:
            self._registro[tarea.destino] = {
                "url": url,
                "parametros": dict(tarea.parametros),
                "fecha": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
                "bytes": len(contenido),
                "sha256": hashlib.sha256(contenido).hexdigest(),
            }

    def _guardar_registro(self) -> None:
        with self._candado:
            texto = json.dumps(self._registro, ensure_ascii=False, indent=1, sort_keys=True)
        self._ruta_registro.write_text(texto, encoding="utf-8")
