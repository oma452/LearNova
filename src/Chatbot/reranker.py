"""Optional local cross-encoder reranker (free, CPU, multilingual).

The default model, cross-encoder/mmarco-mMiniLMv2-L12-H384-v1, is trained
on mMARCO and covers Arabic and English. It is an optional dependency
(eval/requirements.txt: sentence-transformers, which pulls torch); the app
image and CI do not install it, and every caller must degrade cleanly to
the un-reranked hybrid order when it is absent. The model downloads once
from Hugging Face on first use, then runs offline.

Scores are sigmoid-normalised to (0, 1) so the top rerank score can serve
as an abstention signal on the same scale family as the dense cosine.
"""

from __future__ import annotations

import math
import os

DEFAULT_RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


def sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp = math.exp(value)
    return exp / (1.0 + exp)


class CrossEncoderReranker:
    """Lazy cross-encoder; callable(query, results) -> reranked results.

    Each result gets ``rerank_score`` set to the sigmoid of the raw
    cross-encoder logit. ``model`` is injectable for tests (anything with
    ``predict(pairs) -> scores``); no download happens until first use.
    """

    def __init__(self, model_id: str | None = None, model=None):
        self.model_id = model_id or os.environ.get("RERANKER_MODEL_ID") or DEFAULT_RERANKER_MODEL
        self._model = model

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
            except ImportError as exc:
                raise RuntimeError(
                    "Reranker needs sentence-transformers: pip install -r eval/requirements.txt"
                ) from exc
            self._model = CrossEncoder(self.model_id, device="cpu")
        return self._model

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Sigmoid-normalised relevance scores for (query, text) pairs."""
        if not pairs:
            return []
        raw = self._load().predict(pairs)
        return [sigmoid(float(v)) for v in raw]

    def __call__(self, query: str, results: list) -> list:
        if not results:
            return results
        scores = self.score_pairs([(query, r.chunk.text) for r in results])
        for result, score in zip(results, scores, strict=True):
            result.rerank_score = score
        return sorted(results, key=lambda r: r.rerank_score, reverse=True)


_reranker: CrossEncoderReranker | None = None


def get_reranker(model_id: str | None = None) -> CrossEncoderReranker | None:
    """Process-wide reranker, or None when sentence-transformers is absent.

    Returning None (instead of raising) is the clean-degradation contract:
    callers fall back to hybrid order and the dense abstention signal.
    """
    global _reranker
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        return None
    if _reranker is None or (model_id and _reranker.model_id != model_id):
        _reranker = CrossEncoderReranker(model_id)
    return _reranker
