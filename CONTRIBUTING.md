# Contributing

1. Fork, branch from `main` (`feat/...`, `fix/...`), Conventional Commits.
2. Install: `pip install -r src/requirements.txt -r requirements-dev.txt`
3. Before pushing: `ruff check . && ruff format --check . && pytest -q`
   (or `make lint && make test`). Tests use the fake LLM/embedder: no API
   key, no paid calls, ever, in CI.
4. Numbers in docs must come from a rerunnable script (`eval/`,
   `scripts/usage_report.py`). No usage claims without a dated report.
5. Never commit secrets or real student data. `.env.example` placeholders
   only. Manual scripts live in `scripts/manual/` and read tokens from the
   environment.
6. Open a PR against `main` describing what was checked and what was not.
