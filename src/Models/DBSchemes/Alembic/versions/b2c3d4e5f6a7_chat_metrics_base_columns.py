"""chat_metrics updated_at/deleted_at (inherited from BaseModel).

The a1b2c3d4e5f6 migration created chat_metrics without the timestamp
columns the ORM model inherits, so every metrics insert failed against
a migrated database. Found by running the demo stack end to end.

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
"""

from alembic import op

revision = "b2c3d4e5f6a7"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE chat_metrics "
        "ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE "
        "DEFAULT now(), "
        "ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE chat_metrics "
        "DROP COLUMN IF EXISTS deleted_at, "
        "DROP COLUMN IF EXISTS updated_at"
    )
