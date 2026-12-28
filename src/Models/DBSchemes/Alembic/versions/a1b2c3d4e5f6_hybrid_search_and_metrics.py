"""Hybrid search tsvector + chat_metrics table.

Revision ID: a1b2c3d4e5f6
Revises: 784e48394735
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a1b2c3d4e5f6"
down_revision = "784e48394735"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Full-text search over lesson chunks. 'simple' config: Postgres has no
    # Arabic stemmer by default; Arabic normalisation happens in the app
    # (src/Chatbot/retrieval.normalize_arabic) before indexing/querying.
    op.add_column(
        "lesson_chunks",
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('simple', chunk_text)", persisted=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_lesson_chunks_search_vector",
        "lesson_chunks",
        ["search_vector"],
        postgresql_using="gin",
    )
    op.create_table(
        "chat_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("hashed_user_id", sa.String(64), nullable=False, index=True),
        sa.Column("request_type", sa.String(32), nullable=False),
        sa.Column("retrieval_mode", sa.String(32), nullable=False),
        sa.Column("abstained", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("cited_sources", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("latency_ms", sa.Float(), nullable=False),
        sa.Column("tokens_in", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tokens_out", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estimated_cost_usd", sa.Float(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_table("chat_metrics")
    op.drop_index("ix_lesson_chunks_search_vector", table_name="lesson_chunks")
    op.drop_column("lesson_chunks", "search_vector")
