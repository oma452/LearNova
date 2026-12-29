# ADR 0006: Abstention threshold calibration

> **Superseded (2026-12-28):** the default signal is now the
> cross-encoder rerank score, not the dense score. The original dense
> decision is kept below for history.

Current: if the best cross-encoder score over the hybrid top-20 pool is
below `ABSTENTION_THRESHOLD` (0.32, `ABSTENTION_SIGNAL=rerank`), the
tutor abstains. Calibrated by Youden-J sweep on the frozen eval set
(abstention 0.833, false abstention 0.105); the dense fallback
(`ABSTENTION_DENSE_THRESHOLD=0.50`) applies when the optional reranker
dependency is absent. See eval/README.md for the signal comparison.

Original decision: if the best dense retrieval score is below
ABSTENTION_THRESHOLD, the tutor abstains instead of answering from weak
context. The threshold was calibrated by sweeping best dense scores for
the Youden-J optimum (fake-backend optimum 0.14, near the then 0.15
default).
