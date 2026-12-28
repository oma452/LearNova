"""Persistent LangGraph checkpointer factory.

Roadmap human-in-the-loop approval must survive across HTTP requests and
process restarts, keyed by session_id (the graph thread_id). Production uses
LangGraph's Postgres saver against the same database as the app; MemorySaver
is only for tests and local runs without a database.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


async def create_checkpointer(settings):
    """Return a checkpointer based on CHECKPOINTER_BACKEND (postgres|memory)."""
    backend = str(getattr(settings, "CHECKPOINTER_BACKEND", "postgres")).lower()
    if backend == "memory":
        from langgraph.checkpoint.memory import MemorySaver

        logger.warning("CHECKPOINTER_BACKEND=memory: approvals will not survive restarts")
        return MemorySaver()
    try:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from psycopg_pool import AsyncConnectionPool
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise RuntimeError(
            "langgraph-checkpoint-postgres is required for the persistent "
            "checkpointer; install src/requirements.txt or set "
            "CHECKPOINTER_BACKEND=memory for local tests"
        ) from exc
    conn_string = (
        f"postgresql://{settings.POSTGRES_USERNAME}:{settings.POSTGRES_PASSWORD}"
        f"@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}"
        f"/{settings.POSTGRES_MAIN_DATABASE}"
    )
    from psycopg.rows import dict_row

    pool = AsyncConnectionPool(
        conninfo=conn_string,
        max_size=5,
        open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )
    await pool.open()
    saver = AsyncPostgresSaver(pool)
    await saver.setup()
    logger.info("Persistent Postgres checkpointer ready")
    return saver
