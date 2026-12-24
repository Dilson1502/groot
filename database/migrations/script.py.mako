"""${message}."""

from alembic import op

revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    """Describe what the migration does."""
    op.execute("")


def downgrade() -> None:
    """Describe how the migration is undone."""
    op.execute("")
