# LearNova upgrade report (2026-12-28)

Seven stacked PRs (plus follow-up PR #8), merged to `main` on
2026-12-28 with CI green. No paid API calls were made; no hosting
account was created. A later adversarial-audit fix pass (security,
Alembic downgrade chain, eval honesty) is recorded in CHANGELOG.md
under Unreleased.

| Phase | PR | Remote head | What |
|---|---|---|---|
| 1 Honesty | https://github.com/oma452/LearNova/pull/2 | `1e79c453` | Remove unprovable claim/tokens, CORS, logging, pinned deps, SQL identifier validation, ruff/pre-commit |
| 2 Tests+CI | https://github.com/oma452/LearNova/pull/3 | `57370ce9` | FakeLLMProvider, test suite, CI workflow (see blocker), badges |
| 3 Trustworthy tutor | https://github.com/oma452/LearNova/pull/4 | `1c814398` | Citations+pages, abstention, hybrid RRF retrieval, Arabic, persistent HITL |
| 4 Evaluation | https://github.com/oma452/LearNova/pull/5 | `e5284454` | 230-question harness, hard caps, generated README table |
| 5 Demo | https://github.com/oma452/LearNova/pull/6 | `ab5c12ea` | Seed script, /demo UI, compose demo profile |
| 6 Metrics | https://github.com/oma452/LearNova/pull/7 | `0cc051ca` | chat_metrics, /metrics, usage report, admin endpoint |
| 7 Docs | phase-7 PR (this branch) | see PR | README restructure, architecture, ADRs, community files, this report |

GitHub write approvals used: per phase one branch creation + one snapshot
push + one PR creation, plus 7 single-file deletions in phase 1 and one
extra docs push in phase 2. Each approval covered exactly that write.

## Evaluation table (generated, free local embeddings)

Measured 2026-12-28 with backend `local` (embedding
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, generation
`fake-extractive`). Real multilingual embeddings on CPU, no API key, $0.
Generation is still extractive, so answer numbers measure the pipeline,
not an LLM. This supersedes the earlier fake-backend smoke table
(BM25 0.960 beat hybrid 0.915 there because the fake embedder is lexical);
an OpenAI run remains optional, not required. Table regenerated after the
2026-12-28 audit of all 230 questions (13 fixed; the 14 flagged were
adjudicated the same day, 7 fixed and 7 kept as trivially entailed;
not an independent human review, owner spot-check still pending).
Mirrored EN/AR passages both count as gold and the 30 unanswerable
questions are on-topic near-misses.

| Chunking | Mode | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | R@5 EN | R@5 AR |
|---|---|---|---|---|---|---|---|---|
| 700/150 | dense | 0.825 | 0.960 | 0.990 | 0.891 | 0.916 | 0.967 | 0.940 |
| 700/150 | bm25 | 0.895 | 0.975 | 0.980 | 0.931 | 0.944 | 0.967 | 1.000 |
| 700/150 | hybrid | 0.920 | 0.990 | 1.000 | 0.952 | 0.964 | 0.987 | 1.000 |
| 700/150 | hybrid_rerank | 0.865 | 0.960 | 0.985 | 0.903 | 0.923 | 0.953 | 0.980 |
| 400/80 | dense | 0.825 | 0.960 | 0.990 | 0.891 | 0.916 | 0.967 | 0.940 |
| 400/80 | bm25 | 0.895 | 0.975 | 0.980 | 0.931 | 0.944 | 0.967 | 1.000 |
| 400/80 | hybrid | 0.920 | 0.990 | 1.000 | 0.952 | 0.964 | 0.987 | 1.000 |
| 400/80 | hybrid_rerank | 0.865 | 0.960 | 0.985 | 0.903 | 0.923 | 0.953 | 0.980 |

Answers (hybrid ranking, rerank abstention signal, threshold 0.32):
correctness 0.386, citation precision 0.382, abstention on
unanswerable 0.833, false abstention 0.105, cost $0. Citation precision
fell from an earlier 0.657 after fixing a fake-provider bug that quoted
the prompt's "[1]" instruction example as a citation; a 30-item
citation audit (2026-12-28, seed 42) found 6 supported, 23 partially,
1 unsupported, all pages correct. Signal comparison on the hybrid
top-20 pool (Youden J): dense 0.358 (threshold 0.60, false abstention
0.475), rerank 0.728 (0.32, 0.105), combined 0.698 (0.42, 0.135). The previous dense-threshold run scored
abstention 0.733 / false 0.290 at threshold 0.50. Config defaults:
`ABSTENTION_SIGNAL=rerank`, `ABSTENTION_THRESHOLD=0.32`,
`ABSTENTION_DENSE_THRESHOLD=0.50` fallback. Scoring 20 candidates per
question cost p50 2,106 ms on the shared CPU of the eval run.

Honest negatives: chunking settings tie because passages fit in one
chunk; questions share vocabulary with gold passages, so scores are an
upper bound; cross-encoder rerank ranking measured worse than hybrid
(Recall@5 0.960 vs 0.990), so the reranker only scores the pool for
abstention and hybrid stays the default ranking; dense alone (0.960)
does not beat BM25 (0.975) on Recall@5; abstention improved to 0.833
at 0.105 false abstention with the rerank signal but costs ~2.2 s per
question on the eval CPU.

## Tests and coverage (measured locally, 2026-12-28)

- `pytest -q`: **65 passed** (44 at the upgrade, +21 audit-fix
  regression tests), zero OpenAI/network calls (fake backend).
  Includes cross-classroom access control, citation provenance, Arabic
  abstention, roadmap resume across graph instances, SQL identifier
  fuzzing, metrics privacy.
- Coverage (`pytest --cov`): **44% overall**; **49%** for
  `src/Chatbot` + `src/utils` + `src/Stores`. The 70% core target was
  **not** met; most uncovered code is DB/route/service paths that need
  Postgres/Redis integration tests.
- `ruff check .` and `ruff format --check .`: pass (212 files).
- Fresh local clone of the final branch: tests + ruff pass.
- CI runs from `.github/workflows/ci.yml` and is green on main. The
  Codecov badge was removed in the audit fix pass because coverage
  upload produced no badge data; coverage is measured in CI/locally.

## Checked vs unchecked

Checked:
- Prompt claims vs code: student-count claim, hardcoded JWTs, local path,
  786 default, 77 `print(`, MemorySaver location (graph, not controller),
  JWT expiry source, OpenStax licences (Biology/Chemistry now CC BY-NC-SA
  with LLM-ingestion restriction, so the corpus is original text).
- Greps clean: removed figure, token prefix, local path, assistant credit.
- Eval caps refuse paid/oversized runs (ran the refusal paths);
  `make eval-small` and `make eval-full` run literally and regenerate the
  README table.
- `usage_report.py` run literally on a seeded sqlite DB (Markdown + CSV).
- Compose YAML parses; /demo serves; approve/deny routes registered.
- Co-author work and team note intact; no history rewrite (stacked
  branches on top of `main` at `7d1b49b`).

Checked later (2026-12-28): seeded demo login end to end and the GIF
scenario (real capture in docs/assets, Redis was an in-memory fake for
that capture); Alembic `upgrade head`, `alembic check`, `downgrade
base` and re-upgrade on an empty Postgres (pgserver) in the audit fix
pass.

Unchecked / could not run here:
- `docker compose --profile demo up` as a whole, AsyncPostgresSaver
  against a real DB outside CI, Docker image build outside CI.
- gitleaks/detect-secrets: not installed; manual greps above instead.
- Mermaid rendering on GitHub (syntax follows GitHub-supported diagrams;
  verify visually after merge).

## Owner steps (not done for you)

1. ~~Merge PRs in order 1 → 7~~ Done 2026-12-28 (PRs #2-#8 merged).
2. Confirm the deployment wording replacing the README TODO comment.
3. ~~Move `docs/ci-workflow.yml` to `.github/workflows/ci.yml`~~ Done;
   CI is green. Coverage badge removed (no Codecov data).
4. Spot-check the 2026-12-28 audit adjudications (14 flagged: 7 fixed,
   7 kept) and the 30-item citation audit (6 supported, 23 partially,
   1 unsupported); both are audits, not independent human review.
5. ~~Run the paid eval~~ Done free instead on 2026-12-28: local
   multilingual MiniLM embeddings (`make eval-full BACKEND=local`, $0, no
   key), README table regenerated, abstention threshold recalibrated
   0.15 -> 0.32, then 0.32 -> 0.50 after the near-miss set, then the
   rerank signal at 0.32 after the cross-encoder comparison. An OpenAI run remains optional
   (`--backend openai --yes`, est. $0.04, caps apply).
6. ~~Record demo GIF + screenshots~~ Done 2026-12-28: real capture in
   `docs/assets/` (login, cited answer, abstention, upload, analytics),
   embedded in README; recording it exposed and fixed 10 demo-stack bugs
   (login field, upload params, retrieval wiring, metrics migration).
7. Move the `v1.0.0` tag/release to current main: the existing tag
   predates the merged upgrade, so the release does not contain it
   (notes in CHANGELOG.md).
8. Repo settings: description, topics `rag, langgraph, pgvector, fastapi,
   edtech, mcp, arabic-nlp`, website = demo URL, social preview image.
9. Optional live demo deployment (demo data only, rate limit, spending cap).

## CV / portfolio bullets (numbers only from repo scripts)

- Built a reproducible RAG evaluation harness (230 questions: 150 EN,
  50 AR, 30 unanswerable) with hard cost caps; hybrid dense+BM25 retrieval
  reached Recall@5 0.990 overall (EN 0.987, AR 1.000) with free local
  multilingual MiniLM embeddings, ahead of BM25 (0.975) and dense (0.960);
  earlier fake-backend smoke run had BM25 beating the lexical fake
  embedder, reported honestly at the time.
- Made a LangGraph tutor trustworthy: per-answer citations with lesson/page
  provenance, calibrated abstention (local cross-encoder rerank signal,
  threshold 0.32 by Youden-J sweep against on-topic near-miss
  unanswerable questions; abstention 83.3%, false-abstention 10.5%,
  vs 73.3% / 29.0% for the dense signal), and
  enrollment-scoped retrieval
  verified by a cross-classroom access-control test.
- Fixed human-in-the-loop roadmap approval with a persistent Postgres
  checkpointer (resume across requests, tested), and added privacy-safe
  usage metrics (hashed ids) so deployment numbers can be reported from a
  dated `usage_report.py` run instead of estimates.
