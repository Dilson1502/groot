"""Create the tables that the backend reads."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# Each table goes after the ones it references. "IF NOT EXISTS" keeps the data
# of the databases that are older than the migrations: there, the pipeline
# created these same tables.
_TABLES = (
    r"""
    CREATE TABLE IF NOT EXISTS serving.municipalities (
        code text PRIMARY KEY CHECK (code ~ '^\d{5}$'),
        name text NOT NULL,
        department text NOT NULL,
        lat double precision NOT NULL,
        lon double precision NOT NULL,
        elevation_m integer,
        warming_c_per_decade double precision
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.monthly_rainfall (
        code text REFERENCES serving.municipalities,
        month smallint CHECK (month BETWEEN 1 AND 12),
        rainfall_mm integer NOT NULL,
        PRIMARY KEY (code, month)
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.crop_records (
        code text REFERENCES serving.municipalities,
        crop text CHECK (crop IN ('coffee', 'cocoa')),
        quality text NOT NULL,
        suitability_high_pct double precision,
        suitability_medium_pct double precision,
        suitability_low_pct double precision,
        suitability_unsuitable_pct double precision,
        suitability_excluded_pct double precision,
        PRIMARY KEY (code, crop)
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.yearly_yields (
        code text,
        crop text,
        year smallint,
        yield_t_ha double precision,
        harvested_ha integer,
        flag text NOT NULL,
        PRIMARY KEY (code, crop, year),
        FOREIGN KEY (code, crop) REFERENCES serving.crop_records
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.relative_yields (
        code text,
        crop text,
        period text CHECK (period IN ('old', 'new', 'all')),
        value double precision NOT NULL,
        PRIMARY KEY (code, crop, period),
        FOREIGN KEY (code, crop) REFERENCES serving.crop_records
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.crop_validation (
        crop text PRIMARY KEY,
        zone_supported boolean NOT NULL,
        level_supported boolean NOT NULL,
        r2_without double precision NOT NULL,
        r2_with double precision NOT NULL,
        delta_r2 double precision NOT NULL,
        ci_low double precision NOT NULL,
        ci_high double precision NOT NULL
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.location_accuracy (
        crop text REFERENCES serving.crop_validation,
        held_out text CHECK (held_out IN ('municipality', 'department')),
        r2 double precision NOT NULL,
        r2_ci_low double precision NOT NULL,
        r2_ci_high double precision NOT NULL,
        spearman double precision NOT NULL,
        spearman_ci_low double precision NOT NULL,
        spearman_ci_high double precision NOT NULL,
        low_tercile double precision NOT NULL,
        high_tercile double precision NOT NULL,
        pct_high_correct double precision NOT NULL,
        PRIMARY KEY (crop, held_out)
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.crop_periods (
        crop text REFERENCES serving.crop_validation,
        period text CHECK (period IN ('old', 'new', 'all')),
        national_yield_t_ha double precision NOT NULL,
        low_cut double precision NOT NULL,
        high_cut double precision NOT NULL,
        PRIMARY KEY (crop, period)
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.sources (
        position smallint PRIMARY KEY,
        id text NOT NULL UNIQUE,
        url text NOT NULL,
        downloaded_on date NOT NULL
    )
    """,
    r"""
    CREATE TABLE IF NOT EXISTS serving.publication (
        neighbors integer NOT NULL,
        max_distance_km double precision NOT NULL,
        lapse_rate_c_per_km double precision NOT NULL,
        trend_years integer NOT NULL,
        first_climate_year integer NOT NULL,
        first_year integer NOT NULL,
        last_year integer NOT NULL,
        last_year_old_series integer NOT NULL,
        outline jsonb NOT NULL,
        published_at timestamptz NOT NULL DEFAULT now()
    )
    """,
)


def upgrade() -> None:
    """Creates the schema and its tables."""
    op.execute("CREATE SCHEMA IF NOT EXISTS serving")
    for table in _TABLES:
        op.execute(table)


def downgrade() -> None:
    """Drops the schema with its data, which the pipeline can load again."""
    op.execute("DROP SCHEMA serving CASCADE")
