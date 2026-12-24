"""Pruebas de los esquemas, las métricas y los modelos."""

import numpy as np
import pandas as pd
import pytest

from rendimiento import config
from rendimiento.experimentos import otros_datos
from rendimiento.experimentos import panel
from rendimiento.modelos import aprendizaje
from rendimiento.modelos import vecinos
from rendimiento.validacion import esquemas
from rendimiento.validacion import metricas


@pytest.fixture(name="filas")
def _filas():
    codigos = [f"{d:02d}{m:03d}" for d in (5, 17, 25) for m in range(8)]
    return pd.DataFrame([(c, a) for c in codigos for a in range(2008, 2026)],
                        columns=["cod", "anio"])


def test_anios_futuros_entrena_solo_con_el_pasado(filas):
    for entrena, prueba in esquemas.AniosFuturos().particiones(filas):
        assert filas["anio"].iloc[entrena].max() < filas["anio"].iloc[prueba].min()


@pytest.mark.parametrize("digitos, partes", [(5, 5), (2, None)])
def test_grupos_nuevos_no_comparten_grupos_y_cubren_todo(filas, digitos, partes):
    vistos = []
    for entrena, prueba in esquemas.GruposNuevos(digitos, partes).particiones(filas):
        grupo = filas["cod"].str[:digitos]
        assert not set(grupo.iloc[entrena]) & set(grupo.iloc[prueba])
        vistos += list(prueba)
    assert sorted(vistos) == list(range(len(filas)))


def test_aporte_es_cero_si_las_predicciones_son_iguales(filas):
    real = np.random.default_rng(1).normal(size=len(filas))
    cambio = metricas.aporte(real, real * 0.5, real * 0.5, filas["anio"], filas["cod"], 50)
    assert cambio.delta == cambio.ic_inf == cambio.ic_sup == 0


def test_aporte_equivale_a_ponderar_fila_a_fila(filas):
    """El atajo por celdas debe dar lo mismo que repetir las filas."""
    azar = np.random.default_rng(5)
    real, sin, con = azar.normal(size=(3, len(filas)))
    cambio = metricas.aporte(real, sin, con, filas["anio"], filas["cod"], 1)
    pos_anio, pos_cod = pd.factorize(filas["anio"])[0], pd.factorize(filas["cod"])[0]
    n_anio, n_cod = pos_anio.max() + 1, pos_cod.max() + 1
    azar = np.random.default_rng(config.SEMILLA)
    veces = [azar.multinomial(n, np.full(n, 1 / n), size=1)[0] for n in (n_anio, n_cod)]
    repetidas = np.repeat(np.arange(len(filas)), veces[0][pos_anio] * veces[1][pos_cod])
    esperado = (metricas.r2(real[repetidas], con[repetidas])
                - metricas.r2(real[repetidas], sin[repetidas]))
    assert cambio.ic_inf == pytest.approx(esperado)


def test_aporte_detecta_una_mejora_real(filas):
    azar = np.random.default_rng(1)
    real = azar.normal(size=len(filas))
    cambio = metricas.aporte(
        real, np.zeros(len(real)), real + azar.normal(0, 0.3, len(real)), filas["anio"],
        filas["cod"], 200)
    assert cambio.ic_inf > 0.5


def test_panel_recupera_la_pendiente_y_predice_municipios_nuevos(filas):
    azar = np.random.default_rng(2)
    x = filas[["cod"]].assign(lluvia=azar.normal(size=len(filas)))
    efecto = filas["cod"].map({c: i for i, c in enumerate(filas["cod"].unique())})
    y = (efecto + 0.7 * x["lluvia"]).to_numpy()
    modelo = aprendizaje.PanelEfectosFijos()
    modelo.ajustar(x, y)
    np.testing.assert_allclose(modelo.predecir(x), y, atol=1e-8)
    nuevo = modelo.predecir(pd.DataFrame({"cod": ["99999"], "lluvia": [0.0]}))
    assert nuevo[0] == pytest.approx(efecto.mean())


def test_efecto_de_anio_absorbe_una_senal_solo_nacional(filas):
    azar = np.random.default_rng(3)
    nacional = filas["anio"].map(dict(zip(range(2008, 2026), azar.normal(size=18))))
    y = nacional.to_numpy() + azar.normal(0, 0.1, len(filas))
    x = nacional.to_numpy()[:, None]
    solo_municipio = panel.r2_dentro(y, x, [filas["cod"]])
    con_anio = panel.r2_dentro(y, x + azar.normal(0, 1e-3, x.shape),
                               [filas["cod"], filas["anio"]])
    assert solo_municipio > 0.9
    assert con_anio < 0.05


def test_lgbm_es_determinista():
    azar = np.random.default_rng(4)
    x = pd.DataFrame(azar.normal(size=(400, 4)))
    y = x[0].to_numpy() + azar.normal(size=400)
    predicciones = []
    for _ in range(2):
        modelo = aprendizaje.Lgbm()
        modelo.ajustar(x, y)
        predicciones.append(modelo.predecir(x))
    np.testing.assert_array_equal(*predicciones)


def test_distancia_bogota_medellin():
    km = vecinos.distancias_km([4.61], [-74.08], [6.25], [-75.56])[0, 0]
    assert km == pytest.approx(245, abs=5)


def test_factor_nacional_no_usa_la_eva_del_mismo_anio():
    meses = pd.period_range("2012-01", "2016-12", freq="M")
    mensual = pd.Series(10.0 + meses.year - 2012, index=meses)
    eva_t = pd.Series({a: 100.0 + a for a in range(2012, 2017)})
    antes = otros_datos.factor_nacional(eva_t, mensual)
    eva_t[2015] *= 3
    despues = otros_datos.factor_nacional(eva_t, mensual)
    assert antes[2015] == despues[2015]
    assert antes[2016] != despues[2016]
    assert antes[2015] == pytest.approx(13 * 12 / (100 + 2014))


def test_anios_futuros_incluye_un_anio_nuevo_sin_cambiar_el_codigo():
    filas = pd.DataFrame({"cod": "05001", "anio": range(2007, 2028)})
    probados = [int(filas["anio"].iloc[p[0]])
                for _, p in esquemas.AniosFuturos().particiones(filas)]
    assert probados == list(range(2013, 2028))
