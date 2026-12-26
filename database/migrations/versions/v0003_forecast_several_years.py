"""Forecast several years, each with its own test in past years."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

_NEW_TABLES = (
    """
    CREATE TABLE serving.yield_forecasts (
        code text,
        crop text,
        year smallint,
        low_t_ha double precision NOT NULL CHECK (low_t_ha >= 0),
        inner_low_t_ha double precision NOT NULL,
        yield_t_ha double precision NOT NULL,
        inner_high_t_ha double precision NOT NULL,
        high_t_ha double precision NOT NULL,
        PRIMARY KEY (code, crop, year),
        FOREIGN KEY (code, crop) REFERENCES serving.crop_records,
        CHECK (low_t_ha <= inner_low_t_ha),
        CHECK (yield_t_ha BETWEEN inner_low_t_ha AND inner_high_t_ha),
        CHECK (inner_high_t_ha <= high_t_ha)
    )
    """,
    """
    CREATE TABLE serving.forecast_validation (
        crop text PRIMARY KEY REFERENCES serving.crop_validation,
        r2_previous_year double precision NOT NULL,
        r2_model double precision NOT NULL,
        ci_low double precision NOT NULL,
        ci_high double precision NOT NULL
    )
    """,
    """
    CREATE TABLE serving.forecast_years (
        crop text REFERENCES serving.crop_validation,
        year smallint,
        tested_years smallint NOT NULL,
        coverage_pct double precision NOT NULL,
        inner_coverage_pct double precision NOT NULL,
        worst_year smallint NOT NULL,
        worst_coverage_pct double precision NOT NULL,
        PRIMARY KEY (crop, year)
    )
    """,
)
_OLD_TABLES = (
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
    """Replaces the tables. They are empty until the next load."""
    op.execute("DROP TABLE serving.forecast_validation")
    op.execute("DROP TABLE serving.yield_forecasts")
    for table in _NEW_TABLES:
        op.execute(table)


def downgrade() -> None:
    """Returns to the tables of one year, also empty until the next load."""
    op.execute("DROP TABLE serving.forecast_years")
    op.execute("DROP TABLE serving.forecast_validation")
    op.execute("DROP TABLE serving.yield_forecasts")
    for table in _OLD_TABLES:
        op.execute(table)
