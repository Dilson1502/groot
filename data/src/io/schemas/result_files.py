"""Names of the delivered result tables and their files."""

from collections.abc import Mapping
import types

FILES: Mapping[str, str] = types.MappingProxyType({
    "predictions": "predictions.parquet",
    "metrics": "metrics.csv",
    "climate_contribution": "climate_contribution.csv",
    "hyperparameter_sensitivity": "hyperparameter_sensitivity.csv",
    "placebo": "placebo.csv",
    "panel_fixed_effects": "panel_fixed_effects.csv",
    "panel_coefficients": "panel_coefficients.csv",
    "other_data": "other_data.csv",
    "federation_contribution": "federation_contribution.csv",
    "location_validation": "location_validation.csv",
    "forecasts": "forecasts.csv",
    "forecast_comparison": "forecast_comparison.csv",
    "forecast_validation": "forecast_validation.csv",
    "forecast_by_year": "forecast_by_year.csv",
    "horizon_validation": "horizon_validation.csv",
    "horizon_by_year": "horizon_by_year.csv",
    "comparison_validation": "comparison_validation.csv",
    "comparison_odds": "comparison_odds.csv",
    "excluded_records": "excluded_records.csv",
    "audit_by_year": "audit_by_year.csv",
    "outliers": "outliers.csv",
    "national_series": "national_series.csv",
    "eva_vs_federation": "eva_vs_federation.csv",
})
