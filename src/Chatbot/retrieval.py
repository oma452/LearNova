"""Hybrid retrieval core: dense + BM25 fused with Reciprocal Rank Fusion.

This module is deliberately dependency-light (stdlib only) so it can be unit
tested and reused by the evaluation harness without a database. The
PostgreSQL path (pgvector + tsvector) mirrors the same scoring contract:
access control is an allowlist of lesson ids applied *before* ranking, so a
student can never retrieve chunks from classrooms they are not enrolled in.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

# Arabic normalisation for the full-text path: alef variants, ta marbuta,
# alef maksura, diacritics (tashkeel) and tatweel.
_ARABIC_MAP = str.maketrans(
    {
        "إ": "ا",
        "أ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ة": "ه",
        "ى": "ي",
        "ؤ": "و",
        "ئ": "ي",
        "ـ": "",
    }
)
_DIACRITICS = re.compile(r"[\u064b-\u0652\u0670]")
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_ARABIC_RE = re.compile(r"[\u0600-\u06ff]")


def normalize_arabic(text: str) -> str:
    """Normalise Arabic spelling variants so search matches across forms."""
    return _DIACRITICS.sub("", text.translate(_ARABIC_MAP))


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(normalize_arabic(text).lower())


def detect_language(text: str) -> str:
    """Return 'ar' if the text is mostly Arabic script, else 'en'."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "en"
    arabic = sum(1 for c in letters if _ARABIC_RE.match(c))
    return "ar" if arabic / len(letters) > 0.3 else "en"


@dataclass
class Chunk:
    chunk_id: str
    lesson_id: str
    lesson_title: str
    text: str
    page: int | None = None
    embedding: list[float] | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float
    dense_score: float = 0.0
    bm25_score: float = 0.0
    rerank_score: float | None = None

    def source(self, snippet_chars: int = 240) -> dict:
        return {
            "lesson_id": self.chunk.lesson_id,
            "lesson_title": self.chunk.lesson_title,
            "chunk_id": self.chunk.chunk_id,
            "page": self.chunk.page,
            "snippet": self.chunk.text[:snippet_chars],
        }


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def bm25_scores(query: str, docs: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """Okapi BM25 over tokenised docs (Arabic-normalised)."""
    q_terms = tokenize(query)
    if not q_terms or not docs:
        return [0.0] * len(docs)
    doc_tokens = [tokenize(d) for d in docs]
    avg_len = sum(len(d) for d in doc_tokens) / max(len(doc_tokens), 1) or 1.0
    df = Counter()
    for toks in doc_tokens:
        df.update(set(toks))
    n = len(docs)
    scores = []
    for toks in doc_tokens:
        tf = Counter(toks)
        score = 0.0
        for term in q_terms:
            if term not in tf:
                continue
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf[term] + k1 * (1 - b + b * len(toks) / avg_len)
            score += idf * tf[term] * (k1 + 1) / denom
        scores.append(score)
    return scores


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = 60) -> dict[int, float]:
    """Fuse ranked index lists; returns index -> RRF score."""
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return fused


RETRIEVAL_MODES = ("dense", "bm25", "hybrid", "hybrid_rerank")


def search(
    query: str,
    chunks: list[Chunk],
    query_embedding: list[float] | None = None,
    allowed_lesson_ids: set[str] | None = None,
    mode: str = "hybrid",
    limit: int = 5,
    reranker=None,
) -> list[RetrievedChunk]:
    """Rank chunks for a query. Access control first, ranking second.

    ``allowed_lesson_ids=None`` means no restriction (teacher/admin tooling);
    a set (possibly empty) restricts to exactly those lessons.
    """
    if mode not in RETRIEVAL_MODES:
        raise ValueError(f"Unknown retrieval mode: {mode!r} (expected {RETRIEVAL_MODES})")
    if limit <= 0:
        raise ValueError("limit must be positive")
    pool = [c for c in chunks if allowed_lesson_ids is None or c.lesson_id in allowed_lesson_ids]
    if not pool:
        return []

    dense = [
        cosine(query_embedding, c.embedding) if query_embedding and c.embedding else 0.0
        for c in pool
    ]
    bm25 = bm25_scores(query, [c.text for c in pool])
    dense_rank = sorted(range(len(pool)), key=lambda i: dense[i], reverse=True)
    bm25_rank = sorted(range(len(pool)), key=lambda i: bm25[i], reverse=True)

    if mode == "dense":
        order, scores = dense_rank, dense
    elif mode == "bm25":
        order, scores = bm25_rank, bm25
    else:
        fused = reciprocal_rank_fusion([dense_rank, bm25_rank], k=60)
        order = sorted(fused, key=lambda i: fused[i], reverse=True)
        scores = [fused.get(i, 0.0) for i in range(len(pool))]

    results = [
        RetrievedChunk(chunk=pool[i], score=scores[i], dense_score=dense[i], bm25_score=bm25[i])
        for i in order[: max(limit * 4, limit) if mode == "hybrid_rerank" else limit]
    ]
    if mode == "hybrid_rerank" and reranker is not None:
        results = reranker(query, results)[:limit]
    return results[:limit]


ABSTENTION_EN = (
    "I could not find this in your lessons. Please check the lesson material or ask your teacher."
)
ABSTENTION_AR = "لم أجد هذا في دروسك. راجع مادة الدرس أو اسأل معلمك."


ABSTENTION_SIGNALS = ("dense", "rerank", "combined")


def abstention_signal(results: list[RetrievedChunk], signal: str = "dense") -> float:
    """Best relevance score under the named signal, in [0, 1].

    ``dense``: best dense cosine. ``rerank``: best sigmoid cross-encoder
    score (falls back to dense when no result was reranked, e.g. the
    optional reranker dependency is absent). ``combined``: geometric mean
    of the two best scores.
    """
    if signal not in ABSTENTION_SIGNALS:
        raise ValueError(f"Unknown abstention signal: {signal!r} (expected {ABSTENTION_SIGNALS})")
    if not results:
        return 0.0
    dense = max(r.dense_score for r in results)
    if signal == "dense":
        return dense
    reranked = [r.rerank_score for r in results if r.rerank_score is not None]
    if not reranked:
        return dense
    rerank = max(reranked)
    if signal == "rerank":
        return rerank
    return math.sqrt(max(dense, 0.0) * rerank)


def should_abstain(results: list[RetrievedChunk], threshold: float, signal: str = "dense") -> bool:
    """Abstain when nothing was retrieved or the best score is weak.

    The threshold is calibrated on the evaluation set for the named
    signal (see eval/README.md), not guessed.
    """
    if not results:
        return True
    return abstention_signal(results, signal) < threshold


def build_cited_answer(answer_text: str, results: list[RetrievedChunk]) -> dict:
    """Attach numbered sources; markers in the text are [1], [2], ..."""
    return {
        "answer": answer_text,
        "sources": [r.source() for r in results],
        "cited_chunk_ids": [r.chunk.chunk_id for r in results],
    }
