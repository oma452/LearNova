# LearNova upgrade report (2026-12-28)

Seven stacked PRs, merge in order 1 → 7 (each targets the previous branch;
retarget to `main` after each merge if GitHub does not do it automatically).
Nothing was merged by the author of this report. No paid API calls were
made; no hosting account was created.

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

## Evaluation table (generated, fake backend)

Measured 2026-12-28 with backend `fake` (embedding `fake-hashed-bow`,
generation `fake-extractive`). **Fake-backend smoke numbers**: hashed
bag-of-words embedder and extractive generation. They verify the pipeline
end to end; they are not model quality. The paid OpenAI run is an owner
step (estimated $0.04 for the full set at the list prices in
`eval/common.py`, hard caps `--max-questions`/`--max-cost-usd`).

| Chunking | Mode | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | R@5 EN | R@5 AR |
|---|---|---|---|---|---|---|---|---|
| 700/150 | dense | 0.545 | 0.825 | 0.920 | 0.667 | 0.728 | 0.820 | 0.840 |
| 700/150 | bm25 | 0.895 | 0.960 | 0.965 | 0.924 | 0.935 | 0.967 | 0.940 |
| 700/150 | hybrid | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |
| 700/150 | hybrid_rerank | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |
| 400/80 | dense | 0.545 | 0.825 | 0.920 | 0.667 | 0.728 | 0.820 | 0.840 |
| 400/80 | bm25 | 0.895 | 0.960 | 0.965 | 0.924 | 0.935 | 0.967 | 0.940 |
| 400/80 | hybrid | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |
| 400/80 | hybrid_rerank | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |

Answers (hybrid, calibrated threshold 0.14): correctness 0.306, citation
precision 0.538, abstention on unanswerable 0.233, false abstention 0.135,
latency p50 0.02 ms / p95 0.04 ms (in-memory fake), cost $0.

Honest negatives: BM25 beats dense and hybrid with the fake embedder
(expected, it is lexical); chunking settings tie because passages fit in
one chunk; questions share vocabulary with gold passages, so scores are an
upper bound; hybrid_rerank equals hybrid because the reranker is off by
default and not installed in the eval run.

## Tests and coverage (measured locally, 2026-12-28)

- `pytest -q`: **31 passed**, zero OpenAI/network calls (fake backend).
  Includes cross-classroom access control, citation provenance, Arabic
  abstention, roadmap resume across graph instances, SQL identifier
  fuzzing, metrics privacy.
- Coverage (`pytest --cov`): **44% overall**; **49%** for
  `src/Chatbot` + `src/utils` + `src/Stores`. The 70% core target was
  **not** met; most uncovered code is DB/route/service paths that need
  Postgres/Redis integration tests.
- `ruff check .` and `ruff format --check .`: pass (212 files).
- Fresh local clone of the final branch: tests + ruff pass.
- CI has **not run**: the GitHub App cannot push `.github/workflows/*`
  (403). The workflow is `docs/ci-workflow.yml`; the owner moves it to
  `.github/workflows/ci.yml`. Until then badges show no status, not green,
  and the Codecov badge has no data.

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

Unchecked / could not run here (no Docker, Postgres, Redis or browser in
the working VM):
- `docker compose --profile demo up`, seeded login end to end, GIF scenario.
- Alembic `upgrade head` on fresh Postgres, tsvector query, AsyncPostgresSaver
  against a real DB, Docker image build. CI runs these once activated:
  exact commands are in `docs/ci-workflow.yml`.
- gitleaks/detect-secrets: not installed; manual greps above instead.
- Mermaid rendering on GitHub (syntax follows GitHub-supported diagrams;
  verify visually after merge).

## Owner steps (not done for you)

1. Merge PRs in order 1 → 7; ask ahmedwalid00 to review, especially the
   phase-1 formatting diff over shared files (recommendation, not a block).
2. Confirm the deployment wording replacing the README TODO comment.
3. Move `docs/ci-workflow.yml` to `.github/workflows/ci.yml`; confirm CI
   green and coverage badge data.
4. Review a random sample of ≥50 eval questions; do the 30-item manual
   citation check and record judge agreement in `eval/README.md`.
5. Run the paid eval (`cd eval && python run_retrieval.py --backend openai
   --yes`, same for answers; est. $0.04, caps apply), regenerate the README
   table with `--backend openai`, recalibrate the abstention threshold.
6. Record demo GIF + 3 screenshots per `docs/demo.md`; embed in README.
7. Create GitHub release `v1.0.0` after merging (notes in CHANGELOG.md).
8. Repo settings: description, topics `rag, langgraph, pgvector, fastapi,
   edtech, mcp, arabic-nlp`, website = demo URL, social preview image.
9. Optional live demo deployment (demo data only, rate limit, spending cap).

## CV / portfolio bullets (numbers only from repo scripts)

- Built a reproducible RAG evaluation harness (230 questions: 150 EN,
  50 AR, 30 unanswerable) with hard cost caps; hybrid dense+BM25 retrieval
  reached Recall@5 0.915 overall (EN 0.920, AR 0.900) on the fake-backend
  smoke run, with BM25 (0.960) honestly beating the lexical fake embedder's
  dense mode (0.825) - paid-model run pending.
- Made a LangGraph tutor trustworthy: per-answer citations with lesson/page
  provenance, calibrated abstention (threshold 0.14 by Youden-J sweep;
  false-abstention 13.5% on the smoke run), and enrollment-scoped retrieval
  verified by a cross-classroom access-control test.
- Fixed human-in-the-loop roadmap approval with a persistent Postgres
  checkpointer (resume across requests, tested), and added privacy-safe
  usage metrics (hashed ids) so deployment numbers can be reported from a
  dated `usage_report.py` run instead of estimates.
