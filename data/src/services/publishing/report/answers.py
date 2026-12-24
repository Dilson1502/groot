"""First section of the report: the answers to the three questions."""

import pandas as pd

from src.config import settings
from src.io.schemas import output_contract
from src.services.experiments import base
from src.services.experiments import other_data
from src.services.publishing.report import results as results_lib
from src.services.publishing.report.formatting import (
    CROP_LABELS, number, rank_with_interval, select, with_interval)


def render(results: results_lib.Results) -> str:
    """Answers and how to read the figures."""
    return "\n\n".join((
        "# Rendimiento de café y cacao en Colombia: resultados",
        "1. **¿Cuánto aporta el clima?** " + _climate(results),
        "2. **¿Qué otros datos ayudan?** " + _other_data(results),
        "3. **¿Sirve la ubicación para elegir dónde sembrar?** " + _location(results),
        "R² mide qué parte de las diferencias de rendimiento se predice: 1 es perfecto y 0 "
        "equivale a predecir siempre el promedio. IC 95 % es el intervalo de confianza. Un "
        "aporte solo cuenta como demostrado si su intervalo no incluye el cero.",
    ))


def _climate(results: results_lib.Results) -> str:
    rows = {(c, m): results.climate(c, m)
            for c in settings.CROPS for m in results_lib.CLIMATE_MODELS}
    if any(r["ci_low"] > 0 for r in rows.values()):
        opening = "Algo, en al menos un cultivo, al predecir años futuros."
    else:
        opening = "Nada demostrable al predecir años futuros."
    parts = [
        f"{CROP_LABELS[c]} {with_interval(rows[c, 'ridge'])} con ridge y "
        f"{with_interval(rows[c, 'LightGBM'])} con LightGBM" for c in settings.CROPS]
    return (f"{opening} Cambio de R² al añadir el clima al historial del municipio: "
            + "; ".join(parts) + ".")


def _other_data(results: results_lib.Results) -> str:
    row = results.federation(other_data.RULE)
    return (
        f"{_helpful_blocks(results)} En café, corregir el dato del año anterior con la "
        "producción nacional que publica la Federación cambia el R² de "
        f"{number(row['r2_without'])} a {number(row['r2_with'])}: {with_interval(row)}. "
        "Corrige el nivel del país en ese año, no distingue unos municipios de otros, y parte "
        "puede deberse a que las EVA se ajustan a esa cifra. "
        f"{_federation_in_models(results)}")


def _federation_in_models(results: results_lib.Results) -> str:
    """What happens when the models with history receive the same national production."""
    rows = {"ridge": results.federation("ridge"), "LightGBM": results.federation("lgbm")}
    proven = [m for m, r in rows.items() if r["ci_low"] > 0]
    opening = (f"Añadida a los modelos, mejora {' y '.join(proven)}" if proven
               else "Añadida a los modelos no hay mejora demostrable")
    return opening + ": " + "; ".join(f"{m} {with_interval(r)}" for m, r in rows.items()) + "."


def _helpful_blocks(results: results_lib.Results) -> str:
    """Blocks whose interval is above zero with both models."""
    everything = select(results["other_data"], subset=base.ALL)
    phrases = []
    for crop in settings.CROPS:
        positive = everything[(everything["crop"] == crop) & (everything["ci_low"] > 0)]
        times = positive["block"].value_counts()
        both = sorted(output_contract.to_published(b)
                      for b in times.index[times == everything["model"].nunique()])
        phrases.append(f"en {CROP_LABELS[crop]}, {', '.join(both) or 'ninguno'}")
    return ("Bloques que mejoran la predicción de años futuros con los dos modelos: "
            + "; ".join(phrases) + ".")


def _location(results: results_lib.Results) -> str:
    phrases = []
    for crop in settings.CROPS:
        row = results.neighbors(crop)
        ranks = row["spearman_ci_low"] > 0
        if not ranks:
            verdict = "los vecinos no sirven para elegir"
        elif row["r2"] <= 0:
            verdict = "solo como orientación gruesa: ordena zonas, pero no acierta el nivel"
        else:
            verdict = "sí, con el acierto que se indica"
        phrases.append(
            f"En {CROP_LABELS[crop]}, {verdict}. Correlación de orden "
            f"{rank_with_interval(row)}, R² {number(row['r2'])}; los municipios señalados como "
            f"altos rindieron {number(row['high_tercile'])} veces el promedio nacional y los "
            f"señalados como bajos, {number(row['low_tercile'])}."
            + ("" if ranks else _best_alternative(results.location_tests(crop))))
    return (f"Prueba: decidir con {results.old_period} según los diez municipios vecinos y "
            f"mirar qué pasó en {results.new_period}. " + " ".join(phrases))


def _best_alternative(tests: pd.DataFrame) -> str:
    """Best ranking of the other models when the neighbors do not rank."""
    best = tests.loc[tests["spearman"].idxmax()]
    if best["spearman_ci_low"] <= 0:
        return " Ningún otro modelo de ubicación ordenó las zonas."
    return (f" El mejor de los otros modelos ({output_contract.to_published(best['model'])}) "
            f"apenas ordena: {rank_with_interval(best)}, con {number(best['high_tercile'])} "
            f"frente a {number(best['low_tercile'])}. Es una señal débil, elegida entre varios "
            "modelos, y no basta para escoger un sitio.")
