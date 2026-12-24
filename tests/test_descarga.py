"""Pruebas del descargador sin red."""

import json

import pytest

from rendimiento.descarga import descargador
from rendimiento.descarga import tipos


class _ClienteFalso:
    """Entrega contenido fijo y cuenta las peticiones."""

    def __init__(self, contenido=b"[1]", falla=False):
        self.peticiones = 0
        self._contenido = contenido
        self._falla = falla

    def obtener(self, url, parametros=(), validador=bool):
        del parametros, validador
        self.peticiones += 1
        if self._falla:
            raise descargador.ErrorDescarga(url)
        return self._contenido


class _FuenteFalsa:
    nombre = "falsa"
    esencial = True
    hilos = 9
    pausa_s = 0.0

    def tareas(self):
        return [tipos.Tarea(f"sub/{i}.json", "http://x", tipos.es_json) for i in range(3)]


def test_reanuda_sin_repetir_lo_descargado(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "0.json").write_bytes(b"[0]")
    cliente = _ClienteFalso()
    descargador.Descargador(tmp_path, cliente).ejecutar(_FuenteFalsa())
    assert cliente.peticiones == 2
    assert (tmp_path / "sub" / "0.json").read_bytes() == b"[0]"


def test_registra_la_fecha_de_descarga(tmp_path):
    descargador.Descargador(tmp_path, _ClienteFalso()).ejecutar(_FuenteFalsa())
    registro = json.loads((tmp_path / "registro_descargas.json").read_text(encoding="utf-8"))
    assert set(registro) == {"sub/0.json", "sub/1.json", "sub/2.json"}
    assert all(r["fecha"] and r["sha256"] for r in registro.values())


def test_un_fallo_detiene_la_fuente_y_no_deja_archivos(tmp_path):
    with pytest.raises(descargador.ErrorDescarga):
        descargador.Descargador(tmp_path, _ClienteFalso(falla=True)).ejecutar(_FuenteFalsa())
    assert not list(tmp_path.glob("sub/*"))


@pytest.mark.parametrize("contenido, valido", [
    (b'[{"a": 1}]', True), (b"<html>error</html>", False), (b'{"errorCode": "x"}', False)])
def test_es_json_rechaza_errores_del_servicio(contenido, valido):
    assert tipos.es_json(contenido) is valido
