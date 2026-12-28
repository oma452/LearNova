# ADR 0005: Persistent Postgres checkpointer for roadmap approval

The graph was compiled per request with an in-memory MemorySaver, so a
roadmap approval could never resume in a later request. The checkpointer
is now LangGraph's AsyncPostgresSaver, built once in the app lifespan and
keyed by session_id (thread_id). The graph interrupts before the approval
gate; approve/deny endpoints update state and resume. MemorySaver remains
only as an explicit test/local fallback (CHECKPOINTER_BACKEND=memory).
