"""Shared eval plumbing: data loading, backends, cost caps, metrics."""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("APP_NAME", "LearNovaEval")
os.environ.setdefault("APP_VERSION", "0.0.0")
for key, value in {
    "OPENAI_API_KEY": "eval-not-a-real-key",
    "POSTGRES_USERNAME": "postgres",
    "POSTGRES_PASSWORD": "postgres",
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5432",
    "POSTGRES_MAIN_DATABASE": "learnova_eval",
    "JWT_SECRET": "eval-secret",
    "JWT_ALGORITHM": "HS256",
    "JWT_ACCESS_TOKEN_EXPIRE_MINUTES": "30",
    "JWT_REFRESH_TOKEN_EXPIRE_DAYS": "7",
    "MAIL_USERNAME": "eval@example.com",
    "MAIL_PASSWORD": "eval",
    "MAIL_FROM": "eval@example.com",
    "MAIL_FROM_NAME": "Eval",
    "MAIL_SERVER": "localhost",
    "MAIL_PORT": "1025",
    "DOMAIN": "http://localhost:8000",
    "REDIS_HOST": "localhost",
    "REDIS_PORT": "6379",
    "CELERY_BROKER_URL": "redis://localhost:6379/0",
    "CELERY_RESULT_BACKEND": "redis://localhost:6379/1",
    "CELERY_TASK_ACKS_LATE": "true",
    "CELERY_TASK_TIME_LIMIT": "300",
    "CELERY_WORKER_CONCURRENCY": "1",
    "VECTOR_DB_BACKEND": "PGVECTOR",
    "VECTOR_DB_DISTANCE_METHOD": "cosine",
    "VECTOR_DB_PGVEC_INDEX_THRESHOLD": "100",
    "GENERATION_BACKEND": "fake",
    "EMBEDDING_BACKEND": "fake",
    "GENERATION_MODEL_ID": "fake-extractive",
    "EMBEDDING_MODEL_ID": "fake-hashed-bow",
    "EMBEDDING_MODEL_SIZE": "256",
    "INPUT_DEFAULT_MAX_CHARACTERS": "4000",
    "GENERATION_DEFAULT_MAX_TOKENS": "1000",
    "GENERATION_DEFAULT_TEMPERATURE": "0.0",
}.items():
    os.environ.setdefault(key, value)

DATA = Path(__file__).parent / "data"

# Rough public list prices (USD per 1M tokens) used only for the printed
# estimate and hard cap. Verify before a paid run; the cap aborts first.
PRICES = {
    "gpt-4o-mini": (0.15, 0.60),
    "text-embedding-3-small": (0.02, 0.0),
    "fake-extractive": (0.0, 0.0),
    "fake-hashed-bow": (0.0, 0.0),
}


def load_jsonl(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def make_backend(name: str):
    """Return (embed_fn, generate_fn, labels). Fake is free and offline."""
    if name == "fake":
        from src.Stores.LLM.Providers.fake_provider import FakeLLMProvider

        fake = FakeLLMProvider()
        return (
            lambda texts: fake.embed_text(texts),
            lambda prompt: fake.generate_text(prompt),
            {"generation": "fake-extractive", "embedding": "fake-hashed-bow"},
        )
    if name == "local":
        from src.Stores.LLM.Providers.local_provider import LocalEmbedderProvider

        local = LocalEmbedderProvider()
        return (
            lambda texts: local.embed_text(texts),
            lambda prompt: local.generate_text(prompt),
            {"generation": "fake-extractive", "embedding": local.embedding_model_id},
        )
    if name == "openai":
        api_key = os.environ.get("OPENAI_API_KEY", "")
        if not api_key or api_key == "eval-not-a-real-key":
            raise SystemExit("OPENAI_API_KEY must be set for --backend openai")
        from src.Stores.LLM.Providers.openai_provider import OpenAIProvider

        provider = OpenAIProvider(
            api_key=api_key,
            default_input_max_characters=4000,
            default_generation_max_output_tokens=500,
            default_generation_temperature=0.0,
        )
        provider.set_generation_model("gpt-4o-mini")
        provider.set_embedding_model("text-embedding-3-small", 1536)
        return (
            lambda texts: provider.embed_text(texts),
            lambda prompt: provider.generate_text(prompt),
            {"generation": "gpt-4o-mini", "embedding": "text-embedding-3-small"},
        )
    raise SystemExit(f"Unknown backend: {name} (expected fake|local|openai)")


def estimate_cost(backend: str, n_questions: int, n_chunks: int) -> float:
    """Printed estimate before any run; fake backend is always $0."""
    if backend in ("fake", "local"):
        return 0.0
    embed_tokens = (n_chunks * 120 + n_questions * 20) / 1e6
    gen_in = n_questions * 600 / 1e6
    gen_out = n_questions * 120 / 1e6
    return (
        embed_tokens * PRICES["text-embedding-3-small"][0]
        + gen_in * PRICES["gpt-4o-mini"][0]
        + gen_out * PRICES["gpt-4o-mini"][1]
    )


def enforce_caps(backend, n_questions, n_chunks, max_questions, max_cost_usd, yes):
    if n_questions > max_questions:
        raise SystemExit(
            f"Refusing: {n_questions} questions exceeds --max-questions {max_questions}"
        )
    cost = estimate_cost(backend, n_questions, n_chunks)
    print(f"Backend: {backend}  questions: {n_questions}  chunks: {n_chunks}")
    print(f"Estimated cost: ${cost:.4f} (hard cap ${max_cost_usd:.2f})")
    if cost > max_cost_usd:
        raise SystemExit("Refusing: estimate exceeds --max-cost-usd cap")
    if backend not in ("fake", "local") and not yes:
        raise SystemExit("Paid backend: re-run with --yes after checking the estimate")
    return cost


def chunk_corpus(corpus, chunk_size, overlap):
    """Split passages with the real ingestion chunker settings."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=min(overlap, chunk_size // 4),
        separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""],
    )
    chunks = []
    for row in corpus:
        pieces = splitter.split_text(row["text"]) or [row["text"]]
        for i, piece in enumerate(pieces):
            chunks.append(
                {
                    "chunk_id": row["chunk_id"] if len(pieces) == 1 else f"{row['chunk_id']}#{i}",
                    "gold_id": row["chunk_id"],
                    "lesson_id": row["lesson_id"],
                    "lesson_title": row["lesson_title"],
                    "language": row["language"],
                    "page": row["page"],
                    "text": piece,
                }
            )
    return chunks


def make_reranker(backend: str):
    """Local cross-encoder reranker for the local backend, else None.

    Fake/openai runs keep hybrid_rerank == hybrid (no reranker), labelled
    as such in the results. The local reranker is free (CPU) and uses the
    same optional sentence-transformers dependency as the embedder.
    """
    if backend != "local":
        return None
    from src.Chatbot.reranker import CrossEncoderReranker

    return CrossEncoderReranker()


def percentile(values, pct):
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, math.ceil(pct / 100 * len(ordered)) - 1)
    return ordered[max(idx, 0)]


def stratified_sample(questions: list[dict], limit: int) -> list[dict]:
    """Deterministic round-robin sample across (language, answerable)
    strata, so a small run still contains Arabic and unanswerable
    questions instead of only the first English answerable ones."""
    if limit >= len(questions):
        return list(questions)
    strata: dict[tuple, list[dict]] = {}
    for q in questions:
        strata.setdefault((q.get("language"), q.get("answerable")), []).append(q)
    keys = sorted(strata, key=lambda k: (str(k[0]), str(k[1])))
    sampled, index = [], 0
    while len(sampled) < limit:
        progressed = False
        for key in keys:
            group = strata[key]
            if index < len(group) and len(sampled) < limit:
                sampled.append(group[index])
                progressed = True
        if not progressed:
            break
        index += 1
    return sampled
