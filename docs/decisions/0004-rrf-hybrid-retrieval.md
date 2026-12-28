# ADR 0004: Hybrid retrieval with Reciprocal Rank Fusion

Dense cosine scores and BM25/ts_rank scores are not on comparable scales,
so LearNova fuses rankings, not scores: RRF with k=60 over the dense
(pgvector) and full-text (tsvector, simple config, Arabic-normalised)
rankings. Modes are configurable (`RETRIEVAL_MODE=dense|bm25|hybrid|
hybrid_rerank`); the cross-encoder reranker is optional and off by
default. The abstention threshold always applies to the dense score so its
meaning does not change with the ranking mode. Eval results by mode are in
the README evaluation table.
