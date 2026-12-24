"""Comprueba los archivos generados. Se omite si el análisis aún no se ha corrido."""

import json

import pandas as pd
import pytest

from rendimiento import config
from rendimiento.descarga import __main__ as descarga
from rendimiento.experimentos import ubicacion
from rendimiento.informes import markdown

_RUTAS = config.rutas_por_defecto()
_APORTE = {"delta_R2", "ic_inf", "ic_sup"}
_COLUMNAS = {
    "metricas.csv": {"esquema", "cultivo", "modelo", "n", "R2", "RMSE", "MAE"},
    "registros_excluidos.csv": {"cultivo", "cod", "anio", "motivo"},
    "auditoria_por_anio.csv": {
        "cultivo", "anio", "pct_repite_rend", "pct_mismo_factor", "correl_anio_anterior"},
    "serie_nacional.csv": {
        "cultivo", "anio", "produccion", "cosechada", "rend_nacional", "millones_sacos_60kg"},
    "eva_vs_fnc.csv": {"anio", "EVA_t", "FNC_t", "EVA/FNC"},
    "aporte_clima.csv": {"cultivo", "esquema", "subconjunto", "sin", "con"} | _APORTE,
    "placebo_lgbm.csv": {"cultivo", "semilla", "R2"},
    "aporte_fnc.csv": {"subconjunto", "modelo", "bloque", "R2_sin", "R2_con"} | _APORTE,
    "ubicacion_validacion.csv": {
        "cultivo", "entrena", "evalua", "esquema", "modelo", "R2", "spearman", "tercio_bajo",
        "tercio_alto"},
}
_MODELOS_FUTUROS = {
    "base: año anterior", "base: promedio histórico", "ridge: historial",
    "ridge: historial+clima", "lgbm: historial", "lgbm: historial+clima+ENSO",
    "lgbm: solo clima", "panel EF + clima"}

pytestmark = pytest.mark.skipif(
    not (_RUTAS.resultados / "ubicacion_validacion.csv").exists() or not _RUTAS.informe.exists(),
    reason="falta correr el análisis")


def _leer(nombre):
    return pd.read_csv(_RUTAS.resultados / nombre, dtype={"cod": str})


@pytest.mark.parametrize("nombre", sorted(_COLUMNAS))
def test_columnas_obligatorias(nombre):
    tabla = _leer(nombre)
    assert _COLUMNAS[nombre] <= set(tabla.columns)
    assert len(tabla)
    if "cultivo" in tabla:
        assert set(tabla["cultivo"]) == {"CAFE", "CACAO"}
    if "cod" in tabla:
        assert tabla["cod"].str.fullmatch(r"\d{5}").all()


def test_predicciones_completas_y_en_las_mismas_filas():
    tabla = pd.read_parquet(_RUTAS.resultados / "predicciones.parquet")
    assert list(tabla.columns) == [
        "cultivo", "cod", "anio", "rend", "lag1", "esquema", "modelo", "pred"]
    assert set(tabla.loc[tabla["esquema"] == "años futuros", "modelo"]) == _MODELOS_FUTUROS
    assert not tabla.duplicated(["cultivo", "esquema", "modelo", "cod", "anio"]).any()
    # Mismo conjunto de filas para todos los modelos de un esquema.
    claves = pd.util.hash_pandas_object(tabla[["cod", "anio"]], index=False)
    huellas = claves.groupby([tabla["cultivo"], tabla["esquema"], tabla["modelo"]]).sum()
    assert (huellas.groupby(level=[0, 1]).nunique() == 1).all()


def test_metricas_salen_de_las_predicciones():
    tabla = pd.read_parquet(_RUTAS.resultados / "predicciones.parquet")
    metricas = _leer("metricas.csv").set_index(["esquema", "cultivo", "modelo"])["R2"]
    for clave, g in tabla.groupby(["esquema", "cultivo", "modelo"]):
        r2 = 1 - ((g["rend"] - g["pred"]) ** 2).sum() / ((g["rend"] - g["rend"].mean()) ** 2).sum()
        assert metricas[clave] == pytest.approx(r2, abs=1e-4)


def test_filas_y_repeticiones_obligatorias():
    assert (_leer("placebo_lgbm.csv").groupby("cultivo")["semilla"].count() >= 20).all()
    fnc = _leer("aporte_fnc.csv")
    assert "todo 2014-2025" in set(fnc["subconjunto"])
    assert {"regla", "ridge", "lgbm"} == set(fnc["modelo"])
    assert "+ producción FNC anual" in set(fnc["bloque"])
    assert "vecinos (10 más cercanos)" in set(_leer("ubicacion_validacion.csv")["modelo"])


def test_el_informe_coincide_con_los_csv():
    tablas = {r.name: _leer(r.name) for r in _RUTAS.resultados.glob("*.csv")}
    ruta_fallos = _RUTAS.crudos / descarga.ARCHIVO_FALLOS
    fallos = json.loads(ruta_fallos.read_text(encoding="utf-8"))
    texto = _RUTAS.informe.read_text(encoding="utf-8")
    assert texto == markdown.Informe(tablas, fallos).texto()
    assert "nan" not in texto.split()
    # Una cifra calculada aparte, para no depender solo del generador.
    razon = tablas["eva_vs_fnc.csv"].set_index("anio")["EVA/FNC"]
    antes, desde = razon[razon.index <= 2012], razon[razon.index >= 2013]
    assert f"entre {antes.min():.2f} y {antes.max():.2f} veces" in texto
    assert f"entre {desde.min():.2f} y {desde.max():.2f} desde 2013" in texto


def test_la_app_coincide_con_los_csv():
    meta = json.loads((_RUTAS.app / "meta.json").read_text(encoding="utf-8"))
    tabla = _leer("ubicacion_validacion.csv")
    clima = _leer("aporte_clima.csv")
    for cultivo, datos in meta["cultivos"].items():
        fila = tabla[
            (tabla["cultivo"] == cultivo) & (tabla["entrena"] == "viejo")
            & (tabla["evalua"] == "nuevo") & (tabla["esquema"] == ubicacion.MUNICIPIO_NO_VISTO)
            & (tabla["modelo"] == ubicacion.VECINOS)].iloc[0]
        for campo, valor in datos["municipio"].items():
            assert valor == pytest.approx(fila[campo], abs=6e-4)
        assert datos["respaldada"] == (fila["spearman_ic_inf"] > 0)
        futuro = clima[
            (clima["cultivo"] == cultivo) & (clima["esquema"] == "años futuros")
            & (clima["subconjunto"] == "todo") & (clima["sin"] == "lgbm: historial")].iloc[0]
        assert datos["clima"]["delta_R2"] == pytest.approx(futuro["delta_R2"], abs=6e-4)
