import pkgutil

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

import src.Models.DBSchemes.Schemes as _schemes

for _m in pkgutil.iter_modules(_schemes.__path__):  # complete mapper registry
    __import__(f"src.Models.DBSchemes.Schemes.{_m.name}")

from src.Models.DBSchemes.Schemes.base import BaseModel
from src.Models.DBSchemes.Schemes.chat_metrics import ChatMetric, hash_user_id
from src.Models.services.usage_metrics_service import record_chat_metric, usage_aggregates


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(
            lambda sync: BaseModel.metadata.create_all(sync, tables=[ChatMetric.__table__])
        )
        # lessons/lesson_chunks are counted too; create minimal stand-ins
        from sqlalchemy import text

        await conn.execute(text("CREATE TABLE lessons (lesson_id TEXT PRIMARY KEY)"))
        await conn.execute(text("CREATE TABLE lesson_chunks (chunk_id TEXT PRIMARY KEY)"))
        await conn.execute(text("INSERT INTO lessons VALUES ('l1'), ('l2')"))
        await conn.execute(text("INSERT INTO lesson_chunks VALUES ('c1'), ('c2'), ('c3')"))
    maker = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        yield s


async def test_metrics_aggregates_and_privacy(session):
    for i in range(4):
        await record_chat_metric(
            session,
            user_id=f"2200{i % 2}",
            request_type="lesson_question",
            retrieval_mode="hybrid",
            abstained=(i == 3),
            cited_sources=2 if i < 3 else 0,
            latency_ms=100.0 + i,
            estimated_cost_usd=0.001,
        )
    data = await usage_aggregates(session)
    assert data["questions_asked"] == 4
    assert data["answers_with_citations"] == 3
    assert data["abstention_rate"] == 0.25
    assert data["active_students_monthly"] == 2
    assert data["lessons_uploaded"] == 2
    assert data["chunks_indexed"] == 3
    # privacy: stored id is a hash, never the raw student id
    from sqlalchemy import select

    rows = (await session.scalars(select(ChatMetric))).all()
    assert all(
        r.hashed_user_id == hash_user_id("22000") or r.hashed_user_id == hash_user_id("22001")
        for r in rows
    )
    assert all("2200" not in r.hashed_user_id for r in rows)
