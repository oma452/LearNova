# Changelog

## Unreleased - standout upgrade (stacked PRs, merge in order)

- Phase 1: removed unprovable student-count claim and hardcoded tokens;
  CORS, logging, pinned deps, SQL identifier validation, ruff + pre-commit.
- Phase 2: FakeLLMProvider, 31-test suite incl. cross-classroom access
  control, CI workflow (owner activates the workflow file, ADR 0002).
- Phase 3: citations with page numbers, abstention, hybrid dense+BM25
  retrieval (RRF), Arabic normalisation, persistent HITL checkpointer with
  approve/deny endpoints.
- Phase 4: evaluation harness (230 questions EN/AR/unanswerable), hard
  cost caps, generated README table, fake-backend results labelled honestly.
- Phase 5: seeded demo school, single-page UI at /demo, compose demo
  profile.
- Phase 6: chat_metrics, Prometheus /metrics, usage report + admin
  analytics endpoint.
- Phase 7: README restructure, architecture docs, ADRs, community files.

## 0.1.0

- Initial platform: FastAPI + SQLAlchemy + pgvector + Redis + Celery,
  LangGraph tutor with MCP lesson retrieval.
