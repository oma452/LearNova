# ADR 0001: Prompt claims checked against the code (2026-12-28)

Verified true: unprovable student-count claim (README), hardcoded JWTs and a hardcoded local
path in `src/Tests/`, `default_vector_size=786`, 77 `print(` calls in `src/`,
`MemorySaver`, unpinned `mcp`/`modelcontextprotocol`, deprecated `aioredis`
and `PyPDF2`.

Corrections:
- `MemorySaver` is created in `ChatbotGraph.build_graph()`
  (`src/Chatbot/Agent/Graph/chatbot_graph.py`), not in
  `ChatbotController.__init__` (the controller rebuilds the graph per
  request, which is the actual resume bug).
- JWT access expiry already reads `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` from
  settings; the mismatch was the hardcoded 3600s JTI blocklist TTL and the
  README note. The TTL now derives from the same setting.
- OpenStax Biology 2e / Chemistry 2e are currently CC BY-NC-SA 4.0 with an
  LLM-ingestion restriction, not CC BY 4.0 as the plan assumed. The eval
  corpus therefore uses original fact-based passages with provenance URLs
  (see `eval/data/SOURCES.md`), not copied OpenStax text.
