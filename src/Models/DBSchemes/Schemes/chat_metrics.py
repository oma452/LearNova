"""Chat usage metrics: aggregates only, never raw identifiers or text."""

import hashlib

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, func

from .base import BaseModel


def hash_user_id(user_id: str) -> str:
    """One-way hash so metrics rows cannot be tied back to a student."""
    return hashlib.sha256(f"learnova-metrics:{user_id}".encode()).hexdigest()


class ChatMetric(BaseModel):
    __tablename__ = "chat_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    hashed_user_id = Column(String(64), nullable=False, index=True)
    request_type = Column(String(32), nullable=False)
    retrieval_mode = Column(String(32), nullable=False)
    abstained = Column(Boolean, nullable=False, default=False)
    cited_sources = Column(Integer, nullable=False, default=0)
    latency_ms = Column(Float, nullable=False)
    tokens_in = Column(Integer, nullable=False, default=0)
    tokens_out = Column(Integer, nullable=False, default=0)
    estimated_cost_usd = Column(Float, nullable=False, default=0.0)
