"""Pruebas de la limpieza de las EVA."""

import json

import pandas as pd
import pytest

from rendimiento import auditoria
from rendimiento.datos import eva


def _registros(filas):
    tabla = pd.DataFrame(filas, columns=["cod", "anio", "cosechada", "produccion"])
    return tabla.assign(cultivo="CAFE", sembrada=tabla["cosechada"])


def test_normalizar_codigo_recupera_el_cero_inicial():
    assert list(eva.normalizar_codigo(pd.Series(["5001", "05001", 5001]))) == ["05001"] * 3


def test_depurar_registra_cada_motivo():
    resultado = eva.depurar(_registros([
        ("05001", 2010, 100, 90), ("05002", 2010, 0, 10), ("05003", 2010, 10, 0),
        ("05004", 2010, 10, 40), ("05005", 2010, None, 5)]))
    assert list(resultado.validos["cod"]) == ["05001"]
    motivos = resultado.excluidos.set_index("cod")["motivo"].to_dict()
    assert motivos == {
        "05002": eva.MOTIVO_SIN_COSECHA, "05003": eva.MOTIVO_SIN_PRODUCCION,
        "05004": eva.MOTIVO_MAXIMO, "05005": eva.MOTIVO_SIN_COSECHA}


def test_salto_de_escala_exige_varios_municipios_a_la_vez():
    def serie(cod, medio):
        return [(cod, 2007, 100, 20), (cod, 2008, 100, medio), (cod, 2009, 100, 20)]

    en_grupo = sum((serie(f"2500{i}", 200) for i in range(5)), [])
    aislado = serie("05001", 200)
    resultado = eva.depurar(_registros(en_grupo + aislado))
    assert set(resultado.excluidos["cod"]) == {f"2500{i}" for i in range(5)}
    assert set(resultado.excluidos["motivo"]) == {eva.MOTIVO_ESCALA}


def test_auditoria_distingue_copia_de_ajuste_uniforme():
    filas = []
    for i in range(10):
        rend = 50 + 5 * i
        filas += [(f"0500{i}", 2010, 100, rend), (f"0500{i}", 2011, 100, rend),
                  (f"0500{i}", 2012, 100, rend * 1.2)]
    tabla = auditoria.por_anio(eva.depurar(_registros(filas)).validos).set_index("anio")
    assert tabla.loc[2011, "pct_repite_rend"] == 100
    assert not tabla.loc[2011, "ajuste_uniforme"]
    assert tabla.loc[2012, "pct_mismo_factor"] == 100
    assert tabla.loc[2012, "ajuste_uniforme"]


@pytest.mark.parametrize("nuevos, esperado", [(100, 2026), (30, 2025)])
def test_un_anio_a_medio_publicar_no_cuenta(tmp_path, nuevos, esperado):
    filas = [{"a_o": str(a)} for a in (2024, 2025) for _ in range(100)]
    filas += [{"a_o": "2026"}] * nuevos
    (tmp_path / eva.ARCHIVO_NUEVA).write_text(json.dumps(filas), encoding="utf-8")
    assert eva.ultimo_anio(tmp_path) == esperado


def test_valores_atipicos_exige_caer_frente_a_los_dos_vecinos():
    filas = [("05001", 2019, 100, 100), ("05001", 2020, 100, 20), ("05001", 2021, 100, 100),
             ("05002", 2019, 100, 100), ("05002", 2020, 100, 20), ("05002", 2021, 100, 20)]
    tabla = auditoria.valores_atipicos(eva.depurar(_registros(filas)).validos)
    assert tabla[["cod", "anio"]].values.tolist() == [["05001", 2020]]
