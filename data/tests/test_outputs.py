"""Checks the generated files. Skipped when the analysis has not been run yet.

The published names are written out here on purpose: they are the delivery contract, and
these tests must fail if `output_contract` changes any of them.
"""

import os

import pandas as pd
import psycopg
import pytest
from psycopg import rows

from src.config import settings
from src.io.readers import result_tables
from src.services.publishing.report import writer

_PATHS = settings.default_paths()
_CONTRIBUTION = {"delta_R2", "ic_inf", "ic_sup"}
_COLUMNS = {
    "metricas.csv": {"esquema", "cultivo", "modelo", "n", "R2", "RMSE", "MAE"},
    "registros_excluidos.csv": {"cultivo", "cod", "anio", "motivo"},
    "auditoria_por_anio.csv": {
        "cultivo", "anio", "pct_repite_rend", "pct_mismo_factor", "correl_anio_anterior"},
    "valores_atipicos.csv": {"cultivo", "cod", "anio", "rend", "razon"},
    "serie_nacional.csv": {
        "cultivo", "anio", "produccion", "cosechada", "rend_nacional", "millones_sacos_60kg"},
    "eva_vs_fnc.csv": {"anio", "EVA_t", "FNC_t", "EVA/FNC"},
    "aporte_clima.csv": {"cultivo", "esquema", "subconjunto", "sin", "con"} | _CONTRIBUTION,
    "placebo_lgbm.csv": {"cultivo", "semilla", "R2"},
    "aporte_fnc.csv": {
        "subconjunto", "modelo", "bloque", "R2_sin", "R2_con"} | _CONTRIBUTION,
    "ubicacion_validacion.csv": {
        "cultivo", "entrena", "evalua", "esquema", "modelo", "R2", "spearman", "tercio_bajo",
        "tercio_alto"},
}
_FUTURE_MODELS = {
    "base: año anterior", "base: promedio histórico", "ridge: historial",
    "ridge: historial+clima", "lgbm: historial", "lgbm: historial+clima+ENSO",
    "lgbm: solo clima", "panel EF + clima"}

pytestmark = pytest.mark.skipif(
    not _PATHS.report.exists(), reason="the analysis has not been run")


def _read(name):
    return pd.read_csv(_PATHS.results / name, dtype={"cod": str})


@pytest.mark.parametrize("name", sorted(_COLUMNS))
def test_mandatory_columns(name):
    table = _read(name)
    assert _COLUMNS[name] <= set(table.columns)
    assert len(table)
    if "cultivo" in table:
        assert set(table["cultivo"]) == {"CAFE", "CACAO"}
    if "cod" in table:
        assert table["cod"].str.fullmatch(r"\d{5}").all()


def test_predictions_are_complete_and_on_the_same_rows():
    table = pd.read_parquet(_PATHS.results / "predicciones.parquet")
    assert list(table.columns) == [
        "cultivo", "cod", "anio", "rend", "lag1", "esquema", "modelo", "pred"]
    assert set(table.loc[table["esquema"] == "años futuros", "modelo"]) == _FUTURE_MODELS
    assert not table.duplicated(["cultivo", "esquema", "modelo", "cod", "anio"]).any()
    keys = pd.util.hash_pandas_object(table[["cod", "anio"]], index=False)
    digests = keys.groupby([table["cultivo"], table["esquema"], table["modelo"]]).sum()
    assert (digests.groupby(level=[0, 1]).nunique() == 1).all()


def test_metrics_come_from_the_predictions():
    table = pd.read_parquet(_PATHS.results / "predicciones.parquet")
    r2 = _read("metricas.csv").set_index(["esquema", "cultivo", "modelo"])["R2"]
    for key, g in table.groupby(["esquema", "cultivo", "modelo"]):
        residual = ((g["rend"] - g["pred"]) ** 2).sum()
        total = ((g["rend"] - g["rend"].mean()) ** 2).sum()
        assert r2[key] == pytest.approx(1 - residual / total, abs=1e-4)


def test_mandatory_rows_and_repetitions():
    assert (_read("placebo_lgbm.csv").groupby("cultivo")["semilla"].count() >= 20).all()
    federation = _read("aporte_fnc.csv")
    last_year = _read("serie_nacional.csv")["anio"].max()
    assert f"todo 2014-{last_year}" in set(federation["subconjunto"])
    assert {"regla", "ridge", "lgbm"} == set(federation["modelo"])
    assert "+ producción FNC anual" in set(federation["bloque"])
    assert "vecinos (10 más cercanos)" in set(_read("ubicacion_validacion.csv")["modelo"])


def test_the_report_matches_the_tables():
    text = _PATHS.report.read_text(encoding="utf-8")
    assert text == writer.render(_PATHS, result_tables.read_all(_PATHS.results))
    assert "nan" not in text.split()
    # A figure computed separately, so as not to depend only on the generator.
    ratio = _read("eva_vs_fnc.csv").set_index("anio")["EVA/FNC"]
    before, since = ratio[ratio.index <= 2012], ratio[ratio.index >= 2013]
    assert f"entre {before.min():.2f} y {before.max():.2f} veces" in text
    assert f"entre {since.min():.2f} y {since.max():.2f} desde 2013" in text


@pytest.mark.skipif("DATABASE_URL" not in os.environ, reason="there is no database")
def test_the_database_matches_the_tables():
    location, climate = _read("ubicacion_validacion.csv"), _read("aporte_clima.csv")
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=rows.dict_row) as connection:
        served = {r["crop"]: r for r in connection.execute(
            "SELECT * FROM serving.crop_validation JOIN serving.location_accuracy USING (crop) "
            "WHERE held_out = 'municipality'")}
        excluded = connection.execute(
            "SELECT count(*) AS n FROM serving.yearly_yields WHERE yield_t_ha IS NULL"
        ).fetchone()["n"]
    assert excluded == len(_read("registros_excluidos.csv"))
    for crop, published in (("coffee", "CAFE"), ("cocoa", "CACAO")):
        data = served[crop]
        row = location.query(
            "cultivo == @published and entrena == 'viejo' and evalua == 'nuevo' and "
            "esquema == 'municipio no visto' and modelo == 'vecinos (10 más cercanos)'").iloc[0]
        for field, column in (("r2", "R2"), ("spearman", "spearman"),
                              ("low_tercile", "tercio_bajo"), ("high_tercile", "tercio_alto")):
            assert data[field] == pytest.approx(row[column], abs=6e-4)
        assert data["zone_supported"] == (row["spearman_ic_inf"] > 0)
        future = climate.query(
            "cultivo == @published and esquema == 'años futuros' and subconjunto == 'todo' and "
            "sin == 'lgbm: historial'").iloc[0]
        assert data["delta_r2"] == pytest.approx(future["delta_R2"], abs=6e-4)
