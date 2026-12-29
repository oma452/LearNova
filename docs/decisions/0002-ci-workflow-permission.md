# ADR 0002: CI workflow file cannot be pushed by the GitHub App

> **Superseded (2026-12-28):** the owner activated the workflow; CI now
> runs from `.github/workflows/ci.yml` and is green. Kept for history.

Pushing `.github/workflows/ci.yml` returns 403 "Resource not accessible by
integration": the app installation lacks the workflows permission. The
workflow is committed as `docs/ci-workflow.yml`; the owner moves it to
`.github/workflows/ci.yml` (one commit on GitHub web UI or a local clone)
to activate CI. Until then the CI badge has no runs and coverage is only
measured locally. Everything else in phase 2 (tests, fake provider) is
pushed normally.
