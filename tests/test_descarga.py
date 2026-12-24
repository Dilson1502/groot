"""Pruebas del descargador sin red."""

import json

import pytest

from rendimiento.datos import eva
from rendimiento.descarga import descargador
from rendimiento.descarga import fuentes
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


class _FuenteMensual(_FuenteFalsa):
    """Un archivo que cambia en la fuente y otro que depende del año consultado."""

    def __init__(self, fin="2025"):
        self._fin = fin

    def tareas(self):
        return [
            tipos.Tarea("mes.json", "http://x", tipos.es_json, actualizable=True),
            tipos.Tarea("clima.json", "http://x", tipos.es_json, (("end", self._fin),),
                        vigencia=("end",))]


def _correr(carpeta, contenido=b"[1]", falla=False, fin="2025", actualizar=True):
    cliente = _ClienteFalso(contenido, falla)
    ejecutor = descargador.Descargador(carpeta, cliente, actualizar)
    ejecutor.ejecutar(_FuenteMensual(fin))
    return cliente, ejecutor


def test_actualizar_solo_repite_lo_que_cambia_cada_mes(tmp_path):
    _correr(tmp_path)
    assert _correr(tmp_path, actualizar=False)[0].peticiones == 0
    assert _correr(tmp_path, b"[2]")[0].peticiones == 1
    assert (tmp_path / "mes.json").read_bytes() == b"[2]"
    assert (tmp_path / "clima.json").read_bytes() == b"[1]"


def test_un_anio_nuevo_obliga_a_pedir_de_nuevo_el_clima(tmp_path):
    _correr(tmp_path)
    assert _correr(tmp_path, fin="2026", actualizar=False)[0].peticiones == 1
    with pytest.raises(descargador.ErrorDescarga):
        _correr(tmp_path, fin="2027", falla=True, actualizar=False)


@pytest.mark.parametrize("contenido, falla", [(b"[]", False), (b"[1]", True)])
def test_si_la_actualizacion_falla_o_llega_recortada_queda_la_copia(tmp_path, contenido, falla):
    _correr(tmp_path, b"[1, 2, 3, 4]")
    _, ejecutor = _correr(tmp_path, contenido, falla)
    assert (tmp_path / "mes.json").read_bytes() == b"[1, 2, 3, 4]"
    assert set(ejecutor.sin_actualizar) == {"mes.json"}


def test_la_huella_cambia_con_los_datos_y_no_con_la_fecha(tmp_path):
    primera = _correr(tmp_path)[1].huella()
    assert _correr(tmp_path)[1].huella() == primera
    assert _correr(tmp_path, b"[2]")[1].huella() != primera


def test_el_clima_se_pide_hasta_el_ultimo_anio_de_las_eva(tmp_path):
    filas = [{"a_o": str(a)} for a in (2025, 2026) for _ in range(10)]
    (tmp_path / eva.ARCHIVO_NUEVA).write_text(json.dumps(filas), encoding="utf-8")
    (tmp_path / "divipola.json").write_text(json.dumps([{
        "cod_mpio": "5001", "nom_mpio": "A", "dpto": "B", "latitud": "6,2",
        "longitud": "-75,5"}]), encoding="utf-8")
    tarea, = fuentes.NasaPower(tmp_path).tareas()
    assert dict(tarea.parametros)["end"] == "2026"
    assert list(fuentes.Chirps(tmp_path).tareas())[-1].destino == "chirps/202612.tif"
