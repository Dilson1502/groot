"""Published names of the result tables.

The code works in English. The delivered files keep the Spanish names, columns and values
that the project specification fixes, and this module is the only place that knows them.
Every mapping can be reversed, so the report and the backend data are built from the same
published files.
"""

import pandas as pd

from src.config import settings

FILES = {
    "predictions": "predicciones.parquet",
    "metrics": "metricas.csv",
    "climate_contribution": "aporte_clima.csv",
    "hyperparameter_sensitivity": "sensibilidad_hiperparametros.csv",
    "placebo": "placebo_lgbm.csv",
    "panel_fixed_effects": "panel_efectos_fijos.csv",
    "panel_coefficients": "panel_coeficientes.csv",
    "other_data": "otros_datos.csv",
    "federation_contribution": "aporte_fnc.csv",
    "location_validation": "ubicacion_validacion.csv",
    "excluded_records": "registros_excluidos.csv",
    "audit_by_year": "auditoria_por_anio.csv",
    "outliers": "valores_atipicos.csv",
    "national_series": "serie_nacional.csv",
    "eva_vs_federation": "eva_vs_fnc.csv",
}

_COLUMNS = {
    "crop": "cultivo", "code": "cod", "year": "anio", "yield_t_ha": "rend",
    "scheme": "esquema", "model": "modelo", "prediction": "pred", "reason": "motivo",
    "harvested_ha": "cosechada", "production_t": "produccion", "n_pairs": "n_pares",
    "pct_repeats_yield": "pct_repite_rend", "pct_repeats_all": "pct_repite_todo",
    "median_factor": "factor_mediano", "pct_same_factor": "pct_mismo_factor",
    "previous_year_correlation": "correl_anio_anterior",
    "uniform_adjustment": "ajuste_uniforme", "yield_prev": "rend_prev",
    "yield_next": "rend_sig", "ratio": "razon", "municipalities": "municipios",
    "national_yield": "rend_nacional", "million_bags": "millones_sacos_60kg",
    "eva_t": "EVA_t", "federation_t": "FNC_t", "eva_federation_ratio": "EVA/FNC",
    "subset": "subconjunto", "without": "sin", "with_block": "con", "r2": "R2",
    "rmse": "RMSE", "mae": "MAE", "r2_without": "R2_sin", "r2_with": "R2_con",
    "delta_r2": "delta_R2", "ci_low": "ic_inf", "ci_high": "ic_sup", "variant": "variante",
    "seed": "semilla", "fixed_effects": "efectos_fijos", "coefficient": "coeficiente",
    "standard_error": "error_estandar", "p_value": "p_valor", "within_r2": "R2_dentro",
    "shuffled_r2_median": "R2_barajado_mediana", "shuffled_r2_p95": "R2_barajado_p95",
    "block": "bloque", "trained_on": "entrena", "evaluated_on": "evalua",
    "r2_ci_low": "R2_ic_inf", "r2_ci_high": "R2_ic_sup",
    "spearman_ci_low": "spearman_ic_inf", "spearman_ci_high": "spearman_ic_sup",
    "low_tercile": "tercio_bajo", "high_tercile": "tercio_alto",
    "pct_high_correct": "pct_alto_acertado",
}

_VALUES = {
    "coffee": "CAFE", "cocoa": "CACAO",
    # Validation schemes.
    "future years": "años futuros",
    "unseen municipality, with its own history": "municipio nunca visto, con historial propio",
    "unseen municipality, without history": "municipio nunca visto, sin historial",
    "unseen department, with its own history": "departamento nunca visto, con historial propio",
    "unseen department, without history": "departamento nunca visto, sin historial",
    "random split": "división aleatoria",
    "held-out municipality": "municipio no visto",
    "held-out department": "departamento no visto",
    "known municipality": "municipio ya conocido",
    # Models.
    "baseline: previous year": "base: año anterior",
    "baseline: historical mean": "base: promedio histórico",
    "baseline: training mean": "base: promedio de entrenamiento",
    "baseline: national mean": "base: promedio nacional",
    "ridge: history": "ridge: historial",
    "ridge: history+climate": "ridge: historial+clima",
    "lgbm: history": "lgbm: historial",
    "lgbm: history+climate+ENSO": "lgbm: historial+clima+ENSO",
    "lgbm: climate only": "lgbm: solo clima",
    "FE panel + climate": "panel EF + clima",
    "ridge: location": "ridge: ubicación",
    "ridge: location+climate": "ridge: ubicación+clima",
    "lgbm: location": "lgbm: ubicación",
    "lgbm: location+climate+ENSO": "lgbm: ubicación+clima+ENSO",
    "neighbors (10 nearest)": "vecinos (10 más cercanos)",
    "ridge: coordinates and elevation": "ridge: coordenadas y altitud",
    "lgbm: coordinates and elevation": "lgbm: coordenadas y altitud",
    "lgbm: coordinates, elevation, suitability and mean climate":
        "lgbm: coordenadas, altitud, aptitud y clima medio",
    "the municipality itself, earlier": "el propio municipio antes",
    "rule": "regla",
    # Feature blocks.
    "+ full-year Federation production": "+ producción FNC anual",
    "+ January-September Federation production": "+ producción FNC enero-septiembre",
    "+ climate": "+ clima",
    "+ full-year Federation production and climate": "+ producción FNC anual y clima",
    "CHIRPS rainfall": "lluvia CHIRPS", "UPRA suitability": "aptitud UPRA",
    "Agrosavia soils": "suelos Agrosavia", "FINAGRO credit": "crédito FINAGRO",
    "prices": "precios", "coffee plantation technology": "tecnificación del café",
    "mean climate of the site": "clima medio del sitio",
    # Variants, fixed effects and periods.
    "less regularized": "menos regularizado", "more regularized": "más regularizado",
    "simpler": "más simple", "more complex": "más complejo",
    "municipality": "municipio", "municipality + year": "municipio + año",
    "without uniform-adjustment years": "sin años de ajuste uniforme",
    "all": "todo", "old": "viejo", "new": "nuevo",
    # Reasons to exclude a record.
    "no_harvest": "sin área cosechada", "no_production": "sin producción",
    "scale_error": "departamento y año con rendimientos multiplicados por ~10",
    "above_maximum": f"rendimiento superior a {settings.MAX_YIELD_T_HA:g} t/ha",
}

# Parts of values that also carry years or variable names.
_PREFIXES = {"without ": "sin ", "all ": "todo "}
_SUFFIXES = {
    " (retrained)": " (reentrenado)", "_flowering": "_floracion", "_filling": "_llenado",
    "_harvest": "_cosecha"}
_TEXT_COLUMNS = (
    "crop", "scheme", "model", "reason", "subset", "without", "with_block", "variant",
    "fixed_effects", "variable", "block", "trained_on", "evaluated_on")


def _reverse(mapping: dict[str, str]) -> dict[str, str]:
    return {v: k for k, v in mapping.items()}


def _translate(
    value: str, exact: dict[str, str], prefixes: dict[str, str], suffixes: dict[str, str]
) -> str:
    if value in exact:
        return exact[value]
    ending = ""
    for source, target in suffixes.items():
        if value.endswith(source):
            value, ending = value.removesuffix(source), target
    if value in exact:
        return exact[value] + ending
    for source, target in prefixes.items():
        if value.startswith(source):
            value = target + value.removeprefix(source)
            break
    return value + ending


def to_published(value: str) -> str:
    """Published (Spanish) form of a value."""
    return _translate(value, _VALUES, _PREFIXES, _SUFFIXES)


def to_internal(value: str) -> str:
    """Internal (English) form of a published value."""
    return _translate(value, _reverse(_VALUES), _reverse(_PREFIXES), _reverse(_SUFFIXES))


def publish(table: pd.DataFrame) -> pd.DataFrame:
    """Translates the columns and values of an internal table."""
    return _map_text(table, to_published).rename(columns=_COLUMNS)


def restore(table: pd.DataFrame) -> pd.DataFrame:
    """Reverses `publish`."""
    return _map_text(table.rename(columns=_reverse(_COLUMNS)), to_internal)


def _map_text(table: pd.DataFrame, translate) -> pd.DataFrame:
    columns = [c for c in _TEXT_COLUMNS if c in table.columns]
    values = {
        c: table[c].map({v: translate(v) for v in table[c].unique()}) for c in columns}
    return table.assign(**values)
