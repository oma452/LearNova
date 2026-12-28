"""Record chat metrics and compute usage aggregates (no personal data)."""

from __future__ import annotations

import logging
import pkgutil as _pkgutil
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

import src.Models.DBSchemes.Schemes as _schemes

for _m in _pkgutil.iter_modules(_schemes.__path__):  # complete mapper registry
    __import__(f"src.Models.DBSchemes.Schemes.{_m.name}")

from src.Models.DBSchemes.Schemes.chat_metrics import ChatMetric, hash_user_id

logger = logging.getLogger(__name__)


async def record_chat_metric(
    session: AsyncSession,
    *,
    user_id: str,
    request_type: str,
    retrieval_mode: str,
    abstained: bool,
    cited_sources: int,
    latency_ms: float,
    tokens_in: int = 0,
    tokens_out: int = 0,
    estimated_cost_usd: float = 0.0,
) -> None:
    """Best-effort metrics write; never breaks the chat response."""
    try:
        session.add(
            ChatMetric(
                hashed_user_id=hash_user_id(user_id),
                request_type=request_type,
                retrieval_mode=retrieval_mode,
                abstained=abstained,
                cited_sources=cited_sources,
                latency_ms=latency_ms,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                estimated_cost_usd=estimated_cost_usd,
            )
        )
        await session.commit()
    except Exception:
        logger.exception("Failed to record chat metric")
        await session.rollback()


async def usage_aggregates(session: AsyncSession, start=None, end=None) -> dict:
    """Aggregate usage over a date range. Counts and rates only."""
    now = datetime.now(timezone.utc)
    end = end or now
    start = start or (end - timedelta(days=30))
    in_range = (ChatMetric.created_at >= start) & (ChatMetric.created_at <= end)

    async def active_users(days: int) -> int:
        anchor = min(end, now)
        since = anchor - timedelta(days=days)
        value = await session.scalar(
            select(func.count(func.distinct(ChatMetric.hashed_user_id))).where(
                ChatMetric.created_at >= since, ChatMetric.created_at <= anchor
            )
        )
        return int(value or 0)

    questions = int(
        await session.scalar(select(func.count()).select_from(ChatMetric).where(in_range)) or 0
    )
    cited = int(
        await session.scalar(
            select(func.count())
            .select_from(ChatMetric)
            .where(in_range, ChatMetric.cited_sources > 0)
        )
        or 0
    )
    abstained = int(
        await session.scalar(
            select(func.count())
            .select_from(ChatMetric)
            .where(in_range, ChatMetric.abstained.is_(True))
        )
        or 0
    )
    avg_latency = await session.scalar(select(func.avg(ChatMetric.latency_ms)).where(in_range))
    latencies = (await session.scalars(select(ChatMetric.latency_ms).where(in_range))).all()
    latencies = sorted(latencies)
    p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))] if latencies else 0.0
    total_cost = await session.scalar(
        select(func.sum(ChatMetric.estimated_cost_usd)).where(in_range)
    )
    lessons = int(await session.scalar(text("SELECT COUNT(*) FROM lessons")) or 0)
    chunks = int(await session.scalar(text("SELECT COUNT(*) FROM lesson_chunks")) or 0)
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "active_students_daily": await active_users(1),
        "active_students_weekly": await active_users(7),
        "active_students_monthly": await active_users(30),
        "lessons_uploaded": lessons,
        "chunks_indexed": chunks,
        "questions_asked": questions,
        "answers_with_citations": cited,
        "abstention_rate": round(abstained / questions, 4) if questions else 0.0,
        "avg_latency_ms": round(float(avg_latency or 0.0), 2),
        "p95_latency_ms": round(float(p95), 2),
        "total_estimated_cost_usd": round(float(total_cost or 0.0), 4),
    }
