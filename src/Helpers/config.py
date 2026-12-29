from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str
    APP_VERSION: str
    # LLM Config
    OPENAI_API_KEY: str

    # Postgres Config
    POSTGRES_USERNAME: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_MAIN_DATABASE: str

    # JWT Config
    JWT_SECRET: str
    JWT_ALGORITHM: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int

    # Email Config
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_FROM_NAME: str
    MAIL_SERVER: str
    MAIL_PORT: int
    DOMAIN: str

    # Redis Config
    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_DB: int = 0

    # Celery Config
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_TASK_ACKS_LATE: bool
    CELERY_TASK_TIME_LIMIT: int
    CELERY_WORKER_CONCURRENCY: int

    # VectorDB Config
    VECTOR_DB_BACKEND: str
    VECTOR_DB_DISTANCE_METHOD: str
    VECTOR_DB_PGVEC_INDEX_THRESHOLD: int

    # LLM Config
    GENERATION_BACKEND: str
    EMBEDDING_BACKEND: str
    OPENAI_API_KEY: str
    GENERATION_MODEL_ID: str
    EMBEDDING_MODEL_ID: str
    EMBEDDING_MODEL_SIZE: int
    INPUT_DEFAULT_MAX_CHARACTERS: int
    GENERATION_DEFAULT_MAX_TOKENS: int
    GENERATION_DEFAULT_TEMPERATURE: float
    # Upgrade settings (all optional with safe defaults)
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"
    # Ranking stays hybrid: measured hybrid_rerank ranking is worse on
    # the eval set, so the cross-encoder only scores the candidate pool
    # for abstention (and reorders only in hybrid_rerank mode). Without
    # the optional reranker dependency everything degrades to hybrid +
    # dense abstention.
    RETRIEVAL_MODE: str = "hybrid"  # dense|bm25|hybrid|hybrid_rerank
    # Threshold for ABSTENTION_SIGNAL, calibrated on the frozen eval set
    # (see eval/README.md). ABSTENTION_DENSE_THRESHOLD is the fallback
    # used when no rerank score exists (reranker absent/disabled).
    ABSTENTION_SIGNAL: str = "rerank"  # dense|rerank|combined
    ABSTENTION_THRESHOLD: float = 0.32  # rerank-signal calibration 2026-12-28 (frozen set)
    ABSTENTION_DENSE_THRESHOLD: float = 0.5  # near-miss MiniLM calibration 2026-12-28
    RERANKER_ENABLED: bool = True
    LOCAL_EMBEDDING_MODEL_ID: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    RERANKER_MODEL_ID: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
    ADMIN_METRICS_TOKEN: str = ""
    CHECKPOINTER_BACKEND: str = "postgres"  # postgres|memory (memory only for tests)
    # Secret used to HMAC user ids in chat_metrics. Empty falls back to
    # JWT_SECRET; set a dedicated value so rotating JWTs does not change
    # metric pseudonyms (and vice versa).
    METRICS_HASH_SECRET: str = ""
    # Per-IP, per-endpoint auth rate limit (in-process; see SECURITY.md).
    RATE_LIMIT_PER_MINUTE: int = 10
    # Interactive API docs (/docs, /redoc, /openapi.json). Disable in
    # production deployments that do not want the schema public.
    DOCS_ENABLED: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


def get_settings():
    return Settings()
