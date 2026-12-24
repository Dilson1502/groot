"""Detailed sections of the report, one function each."""

import pandas as pd

from src.config import settings
from src.io.schemas import output_contract
from src.modeling.evaluation import schemes
from src.services.experiments import base
from src.services.experiments import model_specs
from src.services.publishing.report import results as results_lib
from src.services.publishing.report.formatting import (
    CROP_LABELS, markdown_table, number, rank_with_interval, reading, select, with_interval)
from src.transforms.location import relative_yield

_label = output_contract.to_published
_MIN_OUTLIERS = 10


# Data quality ---------------------------------------------------------------


def data_quality(results: results_lib.Results) -> str:
    """Problems of the yield records."""
    audit, excluded = results["audit_by_year"], results["excluded_records"]
    ratio = results["eva_vs_federation"].dropna().set_index("year")["eva_federation_ratio"]
    rows = [
        (CROP_LABELS[r.crop], r.year, number(r.pct_repeats_yield, 0),
         number(r.pct_same_factor, 0), number(r.median_factor),
         number(r.previous_year_correlation), "sí" if r.uniform_adjustment else "")
        for r in audit.itertuples()]
    reasons = excluded.groupby(["crop", excluded["reason"].map(_label)]).size()
    pairs = select(results["metrics"], scheme=schemes.RANDOM_SPLIT,
                   model=model_specs.LGBM_CLIMATE)["n"].sum()
    return "\n\n".join((
        "## Calidad de los datos",
        "Las EVA son la única fuente municipal de rendimiento y tienen problemas de origen que "
        "no se pueden arreglar. Limitan lo que cualquier modelo puede aprender: un valor "
        "copiado hace que «repetir el año anterior» parezca acertar.",
        f"- Se usan {int(pairs)} pares de municipio y año con dato el año "
        f"anterior. Se descartaron {len(excluded)} registros: "
        + "; ".join(f"{CROP_LABELS[c]}, {m}: {n}" for (c, m), n in reasons.items()) + ".",
        f"- Café: el total de las EVA fue entre {number(ratio.loc[:2012].min())} y "
        f"{number(ratio.loc[:2012].max())} veces el de la Federación en "
        f"{results.first_year}-2012, y entre {number(ratio.loc[2013:].min())} y "
        f"{number(ratio.loc[2013:].max())} desde 2013. Las dos series están en la misma "
        "unidad, café verde, aunque la nueva diga «pergamino».",
        "Porcentaje de municipios que repite el rendimiento del año anterior, porcentaje que "
        "cambia por el mismo factor (±1 %) y correlación con el año anterior:",
        markdown_table(
            ("Cultivo", "Año", "% repite", "% mismo factor", "Factor mediano", "Correlación",
             "Ajuste uniforme"), rows),
    ))


# Climate --------------------------------------------------------------------


def climate(results: results_lib.Results) -> str:
    """Question 1 in detail."""
    rows = [
        (CROP_LABELS[r["crop"]], _label(r["scheme"]), _label(r["subset"]),
         _label(r["with_block"]), number(r["r2_without"]), number(r["r2_with"]),
         with_interval(r), reading(r))
        for _, r in results["climate_contribution"].iterrows()]
    return "\n\n".join((
        "## 1. Clima",
        f"Modelos que predicen años futuros (prueba {settings.FIRST_TEST_YEAR}-"
        f"{results.last_year}, entrenando solo con años anteriores):",
        _metrics(results["metrics"], schemes.FUTURE_YEARS),
        "Aporte del clima en cada forma de validar:",
        markdown_table(
            ("Cultivo", "Validación", "Años", "Modelo con clima", "R² sin", "R² con", "Cambio",
             "Lectura"), rows),
        "En los municipios nunca vistos, el modelo sí conoce otros municipios del mismo año. "
        "Por eso el clima puede ayudarle a reconocer si fue un año bueno o malo para el país, "
        "algo que no se sabe al predecir un año futuro.",
        _placebo(results["placebo"]), _panel(results["panel_fixed_effects"]),
        _sensitivity(results["hyperparameter_sensitivity"]), _random_split(results["metrics"]),
    ))


def _metrics(metrics: pd.DataFrame, scheme: str) -> str:
    return markdown_table(("Cultivo", "Modelo", "n", "R²", "RMSE", "MAE"), [
        (CROP_LABELS[r.crop], _label(r.model), r.n, number(r.r2), number(r.rmse, 3),
         number(r.mae, 3))
        for r in select(metrics, scheme=scheme).itertuples()])


def _placebo(placebo: pd.DataFrame) -> str:
    phrases = []
    for crop in settings.CROPS:
        own = placebo[placebo["crop"] == crop]
        actual = own.loc[own["seed"].isna(), "r2"].iloc[0]
        chance = own.loc[own["seed"].notna(), "r2"]
        phrases.append(
            f"{CROP_LABELS[crop]}, R² {number(actual, 3)} con el clima real y "
            f"{number(chance.median(), 3)} de mediana (de {number(chance.min(), 3)} a "
            f"{number(chance.max(), 3)}) con años barajados; el real supera a "
            f"{int((chance < actual).sum())} de {len(chance)}")
    return "**Placebo.** Mismo modelo con el clima de otros años: " + "; ".join(phrases) + "."


def _panel(panel: pd.DataFrame) -> str:
    rows = [
        (CROP_LABELS[r.crop], _label(r.fixed_effects), number(r.within_r2, 3),
         number(r.shuffled_r2_median, 3), number(r.shuffled_r2_p95, 3), number(r.p_value, 3))
        for r in panel.itertuples()]
    return "\n\n".join((
        "**Panel: señal nacional o local.** Parte de la variación que explica el clima dentro "
        "de la muestra. Con efecto de año solo queda la diferencia entre municipios en un "
        "mismo año. Si el valor no supera al de años barajados, no hay señal:",
        markdown_table(
            ("Cultivo", "Efectos fijos", "R² dentro", "Barajado, mediana",
             "Barajado, percentil 95", "p"), rows)))


def _sensitivity(sensitivity: pd.DataFrame) -> str:
    rows = [
        (CROP_LABELS[r["crop"]], _label(r["with_block"]), _label(r["variant"]),
         number(r["r2_without"]), number(r["r2_with"]), with_interval(r))
        for _, r in sensitivity.iterrows()]
    return "\n\n".join((
        "**Otros hiperparámetros.** Aporte del clima en años futuros:",
        markdown_table(("Cultivo", "Modelo", "Variante", "R² sin", "R² con", "Cambio"), rows)))


def _random_split(metrics: pd.DataFrame) -> str:
    r2 = select(metrics, model=model_specs.LGBM_CLIMATE).set_index(["crop", "scheme"])["r2"]
    phrases = [
        f"{CROP_LABELS[c]}, {number(r2[c, schemes.RANDOM_SPLIT])} frente a "
        f"{number(r2[c, schemes.FUTURE_YEARS])}" for c in settings.CROPS]
    return ("**Cuánto engaña la división aleatoria.** R² de LightGBM con solo clima al mezclar "
            "filas al azar, frente al de años futuros: " + "; ".join(phrases) + ".")


# Other data -----------------------------------------------------------------


def other_data(results: results_lib.Results) -> str:
    """Question 2 in detail."""
    blocks = sorted(
        ((CROP_LABELS[r["crop"]], _label(r["block"]), r["model"], with_interval(r), reading(r))
         for _, r in select(results["other_data"], subset=base.ALL).iterrows()),
        key=lambda row: row[:3])
    federation = [
        (_label(r["subset"]), _label(r["model"]), _label(r["block"]), number(r["r2_without"]),
         number(r["r2_with"]), with_interval(r), reading(r))
        for _, r in results["federation_contribution"].iterrows()]
    return "\n\n".join((
        "## 2. Otros datos abiertos",
        "Cambio de R² en años futuros al añadir cada bloque, por separado, al historial. Son "
        f"{len(blocks)} comparaciones: por azar, alguna puede salir distinta de cero.",
        markdown_table(("Cultivo", "Bloque", "Modelo", "Cambio", "Lectura"), blocks),
        "**Producción nacional de café.** Usa solo la producción de la Federación del año y "
        "los totales del año anterior, que se conocen antes de publicarse la EVA. Se evalúa "
        "desde 2014, primer año con las dos fuentes de acuerdo el año anterior. `regla` es "
        "repetir el rendimiento del año anterior.",
        markdown_table(
            ("Años", "Modelo", "Bloque", "R² sin", "R² con", "Cambio", "Lectura"), federation),
        "Desde 2013 el total de las EVA coincide casi exactamente con el de la Federación. "
        "Parte de esta mejora puede reflejar que las EVA se ajustan a esa cifra, y no una "
        "predicción de la cosecha de cada municipio.",
    ))


# Location -------------------------------------------------------------------


def location(results: results_lib.Results) -> str:
    """Question 3 in detail."""
    table = results["location_validation"]
    rows = []
    for _, r in table[table["evaluated_on"] != relative_yield.OLD].iterrows():
        ranks = pd.notna(r["spearman"])
        rows.append((
            CROP_LABELS[r["crop"]], f"{_label(r['trained_on'])} → {_label(r['evaluated_on'])}",
            _label(r["scheme"]), _label(r["model"]), number(r["r2"]),
            rank_with_interval(r) if ranks else "",
            number(r["low_tercile"]) if ranks else "",
            number(r["high_tercile"]) if ranks else ""))
    correct = [
        f"{number(results.neighbors(c)['pct_high_correct'], 0)} % en {CROP_LABELS[c]}"
        for c in settings.CROPS]
    return "\n\n".join((
        "## 3. Ubicación",
        "Rendimiento relativo al promedio nacional de cada año, promediado por municipio. "
        f"«Viejo» es {results.old_period} y «nuevo», {results.new_period}. La prueba que se "
        "parece a decidir una siembra es viejo → nuevo. Las columnas de tercios dan el "
        "rendimiento relativo real de los municipios que el modelo puso en el tercio más bajo "
        "y en el más alto.",
        markdown_table(
            ("Cultivo", "Entrena → evalúa", "Validación", "Modelo", "R²", "Spearman",
             "Tercio bajo", "Tercio alto"), rows),
        "De los municipios señalados como altos con los vecinos, viejo → nuevo, acabaron en el "
        "tercio alto " + " y ".join(correct) + "; por azar sería 33 %.",
        "La app muestra una clase de zona solo si el intervalo de Spearman de esa prueba queda "
        "sobre cero. La regla original exigía además R² mayor que cero y se cambió después de "
        "ver los resultados; el motivo está en DECISIONS.md.",
    ))


# Limits ---------------------------------------------------------------------


def limits(results: results_lib.Results) -> str:
    """What the results cannot support."""
    years = results.last_year - results.first_year + 1
    test_years = results.last_year - settings.FIRST_TEST_YEAR + 1
    return "\n".join((
        "## Límites", "",
        "- Los rendimientos son estimaciones municipales reportadas, no mediciones en lotes.",
        "- En 2019 cambió el sistema de reporte. No se puede separar un cambio real de uno de "
        "método, y eso afecta a la comparación viejo → nuevo.",
        "- El clima es el de la cabecera municipal. NASA POWER usa celdas de unos 50 km, que en "
        "la montaña mezclan altitudes muy distintas. Que no aporte aquí no significa que el "
        "clima no afecte al cultivo.",
        f"- Se dispone de pocos años: {years} de rendimiento y {test_years} de prueba. El clima "
        "cambia casi igual en todo el país, así que la muestra efectiva es pequeña.",
        "- El calendario de cosechas solo existe para los años recientes y se aplicó a todos.",
        "- El rendimiento no dice nada de costos, calidad, precios ni acceso."))


def _outliers(outliers: pd.DataFrame) -> list[str]:
    """Years with many municipalities far below their neighboring years."""
    return [
        f"- Si son errores las cifras de {CROP_LABELS[crop]} de {year} en {len(g)} "
        f"municipios: su rendimiento (mediana) es {number(g['ratio'].median())} veces el "
        "menor de los años anterior y siguiente. Se conservaron."
        for (crop, year), g in outliers.groupby(["crop", "year"]) if len(g) >= _MIN_OUTLIERS]


def unverified(results: results_lib.Results) -> str:
    """What could not be checked."""
    lines = [
        "## Lo que no se pudo comprobar", "",
        "- Por qué se repiten o se ajustan los valores: las fuentes no lo documentan.",
        *_outliers(results["outliers"]),
        "- La edad y la variedad de los cultivos, que influyen mucho en el rendimiento: no hay "
        "datos abiertos por municipio y año.",
        "- El acierto dentro de un municipio: no hay datos por lote.",
        "- El crédito FINAGRO empieza en 2020, así que su prueba usa muy pocos años."]
    lines += [f"- No se pudo descargar {n}; se siguió sin esa fuente."
              for n in results.unavailable]
    lines += [f"- No se pudo actualizar {n}; se usó la copia anterior." for n in results.stale]
    return "\n".join(lines)
