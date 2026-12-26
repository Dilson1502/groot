"""Turn the raw sources into the data used by the experiments and the app."""

import logging

from src.config import settings
from src.io.schemas import modeling
from src.io.schemas import sources
from src.transforms.eva import audit
from src.transforms.eva import cleaning
from src.transforms.eva import national
from src.transforms.features import modeling_table

_LOG = logging.getLogger(__name__)
AUDIT_TABLES = (
    "excluded_records",
    "audit_by_year",
    "outliers",
    "national_series",
    "eva_vs_federation",
)


def prepare(data: sources.SourceData) -> modeling.PreparedData:
    """Clean and audit the yield records, and build the modeling tables.

    Args:
        data: Raw data already parsed.

    Returns:
        Data for the experiments, the audit tables and the app.
    """
    cleaned = cleaning.clean(data.records)
    valid = cleaned.valid
    _LOG.info("Last year with complete EVA records: %d", valid["year"].max())
    by_year = audit.summarize_by_year(valid)
    comparison = national.compare_with_federation(
        data.records, data.federation_monthly_t
    )
    builder = modeling_table.ModelingTableBuilder(data)
    flagged = by_year[by_year["uniform_adjustment"]]
    context = modeling.ExperimentContext(
        valid=valid,
        municipalities=data.municipalities,
        tables={c: builder.build(valid, c) for c in settings.CROPS},
        suitability=data.suitability,
        eva_national_t=comparison.set_index("year")["eva_t"],
        federation_monthly_t=data.federation_monthly_t,
        adjusted_years={
            c: tuple(flagged.loc[flagged["crop"] == c, "year"])
            for c in settings.CROPS
        },
    )
    tables = {
        "excluded_records": cleaned.excluded[
            [
                "crop",
                "code",
                "year",
                "reason",
                "harvested_ha",
                "production_t",
                "yield_t_ha",
            ]
        ],
        "audit_by_year": by_year,
        "outliers": audit.find_outliers(valid),
        "national_series": national.compute_national_series(valid),
        "eva_vs_federation": comparison,
    }
    return modeling.PreparedData(context, tables, data.power, data.chirps)
