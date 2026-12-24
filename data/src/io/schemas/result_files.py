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
    "excluded_records": "excluded_records.csv",
    "audit_by_year": "audit_by_year.csv",
    "outliers": "outliers.csv",
    "national_series": "national_series.csv",
    "eva_vs_federation": "eva_vs_federation.csv",
})
