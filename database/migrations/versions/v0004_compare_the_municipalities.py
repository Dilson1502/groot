"""Store how often the forecast told which municipality would yield more."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

_TABLES = (
    """
    CREATE TABLE serving.comparison_tests (
        crop text,
        year smallint,
        favorite_supported boolean NOT NULL,
        floor_supported boolean NOT NULL,
        ceiling_supported boolean NOT NULL,
        score double precision NOT NULL CHECK (score BETWEEN 0 AND 100),
        ci_low double precision NOT NULL,
        ci_high double precision NOT NULL,
        last_yield_score double precision NOT NULL,
        PRIMARY KEY (crop, year),
        FOREIGN KEY (crop, year) REFERENCES serving.forecast_years
    )
    """,
    """
    CREATE TABLE serving.comparison_odds (
        crop text,
        year smallint,
        min_gap_pct smallint CHECK (min_gap_pct >= 0),
        win_pct double precision NOT NULL,
        tie_pct double precision NOT NULL,
        verdict text NOT NULL CHECK (verdict IN ('clear', 'slight', 'tied')),
        PRIMARY KEY (crop, year, min_gap_pct),
        FOREIGN KEY (crop, year) REFERENCES serving.comparison_tests,
        CHECK (win_pct >= 0 AND tie_pct >= 0 AND win_pct + tie_pct <= 100.1)
    )
    """,
)


def upgrade() -> None:
    """Creates the tables. They are empty until the next load."""
    for table in _TABLES:
        op.execute(table)


def downgrade() -> None:
    """Deletes the tables."""
    op.execute("DROP TABLE serving.comparison_odds")
    op.execute("DROP TABLE serving.comparison_tests")
