"""Add the forecast of the next year and its test in past years."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_TABLES = (
    """
    CREATE TABLE serving.yield_forecasts (
        code text,
        crop text,
        low_t_ha double precision NOT NULL CHECK (low_t_ha >= 0),
        inner_low_t_ha double precision NOT NULL,
        yield_t_ha double precision NOT NULL,
        inner_high_t_ha double precision NOT NULL,
        high_t_ha double precision NOT NULL,
        PRIMARY KEY (code, crop),
        FOREIGN KEY (code, crop) REFERENCES serving.crop_records,
        CHECK (low_t_ha <= inner_low_t_ha),
        CHECK (yield_t_ha BETWEEN inner_low_t_ha AND inner_high_t_ha),
        CHECK (inner_high_t_ha <= high_t_ha)
    )
    """,
    """
    CREATE TABLE serving.forecast_validation (
        crop text PRIMARY KEY REFERENCES serving.crop_validation,
        year smallint NOT NULL,
        first_test_year smallint NOT NULL,
        coverage_pct double precision NOT NULL,
        inner_coverage_pct double precision NOT NULL,
        worst_year smallint NOT NULL,
        worst_coverage_pct double precision NOT NULL,
        r2_previous_year double precision NOT NULL,
        r2_model double precision NOT NULL,
        ci_low double precision NOT NULL,
        ci_high double precision NOT NULL
    )
    """,
)


def upgrade() -> None:
    """Creates the tables, empty until the next load."""
    for table in _TABLES:
        op.execute(table)


def downgrade() -> None:
    """Drops the tables, which the pipeline can load again."""
    op.execute("DROP TABLE serving.forecast_validation")
    op.execute("DROP TABLE serving.yield_forecasts")
