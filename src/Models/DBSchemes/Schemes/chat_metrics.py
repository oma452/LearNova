"""Chat usage metrics: aggregates only, never raw identifiers or text."""

import hashlib
import hmac
import os

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, func

from .base import BaseModel


def hash_user_id(user_id: str) -> str:
    """Pseudonymous id: HMAC with a server secret.

    Sequential student ids (22001, 22002, ...) make a plain hash trivially
    reversible by dictionary attack, so the secret (METRICS_HASH_SECRET,
    falling back to JWT_SECRET) is required to reproduce a pseudonym.
    Rows are still linkable to each other within a deployment; this is
    pseudonymisation, not anonymisation.
    """
    secret = os.environ.get("METRICS_HASH_SECRET") or os.environ.get("JWT_SECRET", "")
    if not secret:
        try:
            from src.Helpers.config import get_settings

            settings = get_settings()
            secret = settings.METRICS_HASH_SECRET or settings.JWT_SECRET
        except Exception:
            secret = ""
    return hmac.new(
        secret.encode(), f"learnova-metrics:{user_id}".encode(), hashlib.sha256
    ).hexdigest()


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
