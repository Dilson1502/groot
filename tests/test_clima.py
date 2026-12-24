"""Pruebas de la agregación del clima por fase."""

import numpy as np
import pandas as pd
import pytest

from rendimiento import config
from rendimiento.datos import clima


def _cubo(valores):
    return clima.CuboMensual(("05001",), ("T2M",), config.ANIO_INICIAL_CLIMA, valores[None, None])


@pytest.mark.parametrize("ventana", [(8, 10), (2, 7), (0, 1), (0, 0)])
def test_pesos_de_fase_suman_uno(ventana):
    cosecha = np.full(12, 1 / 12)
    assert clima.pesos_de_fase(cosecha, ventana).sum() == pytest.approx(1)


def test_pesos_de_fase_ubica_los_meses_previos():
    cosecha = np.zeros(12)
    cosecha[0] = 1  # Toda la cosecha en enero.
    pesos = clima.pesos_de_fase(cosecha, (0, 1))
    assert list(np.flatnonzero(pesos)) == [11, 12]  # Diciembre anterior y enero.


def test_anomalias_usan_solo_el_periodo_de_referencia():
    azar = np.random.default_rng(0)
    meses = (config.ANIO_FINAL - config.ANIO_INICIAL_CLIMA + 1) * 12
    valores = azar.normal(20, 1, meses)
    referencia = (config.REFERENCIA_CLIMA[1] - config.REFERENCIA_CLIMA[0] + 1) * 12
    antes = _cubo(valores).anomalias()[0, 0, :referencia]
    valores[referencia:] += 5
    despues = _cubo(valores).anomalias()[0, 0]
    np.testing.assert_allclose(antes, despues[:referencia])
    assert despues[referencia:].mean() > 3


def test_por_fase_toma_el_mes_correcto():
    meses = (config.ANIO_FINAL - config.ANIO_INICIAL_CLIMA + 1) * 12
    valores = np.zeros(meses)
    enero_2010 = (2010 - config.ANIO_INICIAL_CLIMA) * 12
    valores[enero_2010] = 1
    cubo = clima._CuboSinEstandarizar(  # pylint: disable=protected-access
        ("05001",), ("X",), config.ANIO_INICIAL_CLIMA, valores[None, None])
    calendario = pd.DataFrame([[1.0] + [0.0] * 11], index=["nacional"])
    tabla = clima.por_fase(cubo, config.CACAO, calendario, range(2009, 2012))
    assert tabla["X_cosecha"].to_list() == [0, 1, 0]
