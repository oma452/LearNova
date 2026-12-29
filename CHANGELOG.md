# Changelog

## Unreleased

- Security fix pass (adversarial audit): teacher/parent signup now
  requires an admin-provisioned pending record plus one-time claim
  code; email tokens are purpose-checked, expire (24h verify / 1h
  reset) and are single-use via password-hash binding; chat sessions
  and roadmap approval are owner-only; removed the unauthenticated
  `/send_mail` endpoint; `/metrics` requires a token or admin JWT;
  auth rate limiting; upload page/text/chunk caps; refresh tokens use
  the configured 7-day lifetime and logout can revoke them; metrics
  ids are HMAC-pseudonymous; `.dockerignore` excludes `.env*` and
  compose binds Postgres/Redis/Flower to localhost.
- Alembic: env imports all models, `search_vector` declared in the
  model, downgrade chain repaired (verified upgrade head, check,
  downgrade base, re-upgrade on an empty Postgres), and a migration
  restoring `celery_task_executions`.
- Eval: `make eval-small` writes `*-small` results and cannot
  overwrite committed full results; fake-backend runs cannot replace
  the README local table; README latency now separates generation
  from cross-encoder scoring; fake results regenerated.
- Existing JWTs and email links issued before this change are invalid
  (tokens now require iat/jti/refresh claims; email tokens require the
  password-hash fingerprint). Pending accounts provisioned before
  claim codes must be re-provisioned.

## 1.0.0 - 2026-12-28

Standout upgrade, merged to main (PRs #2-#8) with CI green.

- Phase 1: removed unprovable student-count claim and hardcoded tokens;
  CORS, logging, pinned deps, SQL identifier validation, ruff + pre-commit.
- Phase 2: FakeLLMProvider, 31-test suite incl. cross-classroom access
  control, CI workflow (activated by the owner, ADR 0002 superseded).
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
