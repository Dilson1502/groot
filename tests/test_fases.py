"""Las fases hechas se saltan y las fallidas no se dan por buenas."""

import pytest

from rendimiento import fases


class _Trabajo:
    """Acción que cuenta sus ejecuciones y escribe su salida."""

    def __init__(self, salida, escribe=True):
        self.veces = 0
        self._salida = salida
        self._escribe = escribe

    def __call__(self):
        self.veces += 1
        if self._escribe:
            self._salida.write_text("x", encoding="utf-8")


def _fase(tmp_path, nombre, huella="1", escribe=True):
    salida = tmp_path / f"{nombre}.csv"
    trabajo = _Trabajo(salida, escribe)
    return fases.Fase(nombre, (salida,), trabajo, huella), trabajo


def test_segunda_corrida_salta_todo_y_forzar_repite(tmp_path):
    fase, trabajo = _fase(tmp_path, "a")
    fases.Corredor(tmp_path / "m").correr([fase])
    fases.Corredor(tmp_path / "m").correr([fase])
    assert trabajo.veces == 1
    fases.Corredor(tmp_path / "m", forzar=True).correr([fase])
    assert trabajo.veces == 2


def test_si_una_fase_se_repite_tambien_las_siguientes(tmp_path):
    (a, _), (b, trabajo_b) = _fase(tmp_path, "a"), _fase(tmp_path, "b")
    fases.Corredor(tmp_path / "m").correr([a, b])
    a.salidas[0].unlink()
    fases.Corredor(tmp_path / "m").correr([a, b])
    assert trabajo_b.veces == 2


def test_cambiar_el_codigo_invalida_la_fase(tmp_path):
    fase, _ = _fase(tmp_path, "a", huella="1")
    fases.Corredor(tmp_path / "m").correr([fase])
    nueva, trabajo = _fase(tmp_path, "a", huella="2")
    fases.Corredor(tmp_path / "m").correr([nueva])
    assert trabajo.veces == 1


def test_falla_si_falta_una_salida(tmp_path):
    fase, _ = _fase(tmp_path, "a", escribe=False)
    with pytest.raises(RuntimeError, match="a.csv"):
        fases.Corredor(tmp_path / "m").correr([fase])
