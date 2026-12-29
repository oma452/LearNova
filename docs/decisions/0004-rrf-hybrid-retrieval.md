# ADR 0004: Hybrid retrieval with Reciprocal Rank Fusion

> **Superseded in part (2026-12-28):** the cross-encoder is now enabled
> by default and scores the candidate pool for the abstention signal
> (ranking stays hybrid RRF). See ADR 0006 update and eval/README.md.

Dense cosine scores and BM25/ts_rank scores are not on comparable scales,
so LearNova fuses rankings, not scores: RRF with k=60 over the dense
(pgvector) and full-text (tsvector, simple config, Arabic-normalised)
rankings. Modes are configurable (`RETRIEVAL_MODE=dense|bm25|hybrid|
hybrid_rerank`); the cross-encoder reranker scores the pool for
abstention (see superseded note above). Eval results by mode are in
the README evaluation table.
