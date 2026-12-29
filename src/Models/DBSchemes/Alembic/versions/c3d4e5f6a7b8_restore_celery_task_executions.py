"""Restore celery_task_executions table.

The model (and the email idempotency manager) still uses this table,
but it is absent at the previous head, which `alembic check` flagged
once env.py imported every model. Idempotent: deployments that still
have the table are left untouched.

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c3d4e5f6a7b8"
down_revision = "b2c3d4e5f6a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("celery_task_executions"):
        return
    op.create_table(
        "celery_task_executions",
        sa.Column("execution_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("task_name", sa.String(length=255), nullable=False),
        sa.Column("task_args_hash", sa.String(length=64), nullable=False),
        sa.Column("celery_task_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDING"),
        sa.Column("task_args", postgresql.JSONB(), nullable=True),
        sa.Column("result", postgresql.JSONB(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ixz_task_name_args_celery_hash",
        "celery_task_executions",
        ["task_name", "task_args_hash", "celery_task_id"],
        unique=True,
    )
    op.create_index("ixz_task_execution_status", "celery_task_executions", ["status"])
    op.create_index("ixz_task_execution_started_at", "celery_task_executions", ["started_at"])
    op.create_index("ixz_task_execution_completed_at", "celery_task_executions", ["completed_at"])
    op.create_index("ixz_celery_task_id", "celery_task_executions", ["celery_task_id"])


def downgrade() -> None:
    op.drop_table("celery_task_executions", if_exists=True)
