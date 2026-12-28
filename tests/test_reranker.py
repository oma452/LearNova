"""Reranker + abstention-signal tests with a fake cross-encoder.

No model download: the fake model returns canned logits by keyword, so CI
stays offline and never installs sentence-transformers.
"""

from __future__ import annotations

import pytest

from src.Chatbot.reranker import CrossEncoderReranker, get_reranker, sigmoid
from src.Chatbot.retrieval import Chunk, RetrievedChunk, abstention_signal, search, should_abstain


class FakeCrossEncoder:
    """Logit +4 when the text mentions the query keyword, else -4."""

    def predict(self, pairs):
        return [4.0 if "photosynthesis" in text.lower() else -4.0 for _q, text in pairs]


def _chunk(cid, text):
    return Chunk(cid, "lesson-1", "Lesson", text, 1, [1.0, 0.0])


def test_sigmoid_bounds():
    assert sigmoid(0.0) == 0.5
    assert 0.98 < sigmoid(4.0) < 1.0
    assert 0.0 < sigmoid(-4.0) < 0.02
    assert sigmoid(500.0) == pytest.approx(1.0)
    assert sigmoid(-500.0) == pytest.approx(0.0)


def test_reranker_orders_and_sets_scores():
    reranker = CrossEncoderReranker(model=FakeCrossEncoder())
    results = [
        RetrievedChunk(_chunk("a", "The water cycle."), score=0.9, dense_score=0.9),
        RetrievedChunk(_chunk("b", "Photosynthesis in leaves."), score=0.1, dense_score=0.1),
    ]
    ranked = reranker("How do plants make food?", results)
    assert [r.chunk.chunk_id for r in ranked] == ["b", "a"]
    assert ranked[0].rerank_score > 0.98
    assert ranked[1].rerank_score < 0.02


def test_search_hybrid_rerank_uses_reranker():
    chunks = [
        _chunk("a", "The water cycle moves water."),
        _chunk("b", "Photosynthesis converts sunlight into glucose."),
    ]
    ranked = search(
        "photosynthesis",
        chunks,
        [1.0, 0.0],
        mode="hybrid_rerank",
        limit=2,
        reranker=CrossEncoderReranker(model=FakeCrossEncoder()),
    )
    assert ranked[0].chunk.chunk_id == "b"
    assert ranked[0].rerank_score is not None


def test_abstention_signals():
    results = [
        RetrievedChunk(_chunk("a", "x"), score=0.0, dense_score=0.64, rerank_score=0.25),
        RetrievedChunk(_chunk("b", "y"), score=0.0, dense_score=0.36, rerank_score=0.81),
    ]
    assert abstention_signal(results, "dense") == pytest.approx(0.64)
    assert abstention_signal(results, "rerank") == pytest.approx(0.81)
    assert abstention_signal(results, "combined") == pytest.approx((0.64 * 0.81) ** 0.5)
    assert should_abstain(results, threshold=0.9, signal="rerank")
    assert not should_abstain(results, threshold=0.5, signal="rerank")
    assert should_abstain([], threshold=0.1, signal="rerank")
    with pytest.raises(ValueError):
        abstention_signal(results, "bogus")


def test_rerank_signal_falls_back_to_dense_without_reranker():
    results = [RetrievedChunk(_chunk("a", "x"), score=0.0, dense_score=0.42)]
    assert abstention_signal(results, "rerank") == pytest.approx(0.42)
    assert abstention_signal(results, "combined") == pytest.approx(0.42)


def test_get_reranker_degrades_without_dependency(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def blocked(name, *args, **kwargs):
        if name == "sentence_transformers":
            raise ImportError("not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)
    assert get_reranker() is None
