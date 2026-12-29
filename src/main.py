import hmac
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis import asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.Api.routers.AdminRoutes import admin_router
from src.Api.routers.GeneralRoutes.auth_route import auth_router
from src.Api.routers.StudentRoutes import router as student_router
from src.Api.routers.TeachersRoutes.lesson import router as lesson_router
from src.Api.routers.TeachersRoutes.questions_exams import router as questions_exams_router
from src.Api.routers.TeachersRoutes.teachers_info import router as teachers_info_router
from src.Helpers.config import get_settings
from src.Stores.LLM.llm_facatory import LLMProviderFactory
from src.Stores.VectorDB.vectordb_factory import VectorDBProviderFactory

logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Startup: Create DB engine and session factory
    # Use asyncpg driver for SQLAlchemy async engine
    postgres_conn = f"postgresql+asyncpg://{settings.POSTGRES_USERNAME}:{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_MAIN_DATABASE}"

    engine = create_async_engine(postgres_conn)
    session_local = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    vectordb_provider_factory = VectorDBProviderFactory(config=settings, db_client=session_local)
    llm_provider_factory = LLMProviderFactory(config=settings)

    # generation client
    app.generation_client = llm_provider_factory.create(provider=settings.GENERATION_BACKEND)
    app.generation_client.set_generation_model(model_id=settings.GENERATION_MODEL_ID)

    # embedding client
    app.embedding_client = llm_provider_factory.create(provider=settings.EMBEDDING_BACKEND)
    app.embedding_client.set_embedding_model(
        model_id=settings.EMBEDDING_MODEL_ID, embedding_size=settings.EMBEDDING_MODEL_SIZE
    )

    # vectordb client
    app.vectordb_client = vectordb_provider_factory.create(provider=settings.VECTOR_DB_BACKEND)
    await app.vectordb_client.connect()
    # Store the session factory in the app's state
    app.state.db_session_factory = session_local
    # Create and store redis client
    redis = aioredis.from_url(
        f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
        encoding="utf-8",
        decode_responses=True,
    )
    app.state.redis = redis
    # Persistent checkpointer for roadmap approval resume (built once).
    from src.Chatbot.checkpointer import create_checkpointer

    try:
        app.state.checkpointer = await create_checkpointer(settings)
    except Exception:
        logger.exception("Checkpointer unavailable; roadmap approval will not persist")
        app.state.checkpointer = None

    logger.info("--- DB connection established ---")
    yield
    # Shutdown: Close the engine
    await engine.dispose()
    # Close redis
    try:
        await app.state.redis.close()
    except Exception:
        pass
    logger.info("--- DB connection closed ---")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if settings.DOCS_ENABLED else None,
    redoc_url="/redoc" if settings.DOCS_ENABLED else None,
    openapi_url="/openapi.json" if settings.DOCS_ENABLED else None,
)


def cors_allow_credentials(origins) -> bool:
    return "*" not in origins


_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    # Credentialed CORS with a wildcard origin would let any site make
    # authenticated requests; disable credentials in that case.
    allow_credentials=cors_allow_credentials(_cors_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Demo UI (single-page, seeded accounts; see scripts/seed_demo.py)
from pathlib import Path as _Path

from fastapi.staticfiles import StaticFiles as _StaticFiles

_frontend = _Path(__file__).resolve().parents[1] / "frontend"
if _frontend.is_dir():
    app.mount("/demo", _StaticFiles(directory=_frontend, html=True), name="demo")

# Prometheus metrics: requires ADMIN_METRICS_TOKEN, or an admin JWT when
# no token is configured. Never public.
try:
    from prometheus_fastapi_instrumentator import Instrumentator

    Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
except ImportError:
    logger.warning("prometheus-fastapi-instrumentator not installed; /metrics disabled")


@app.middleware("http")
async def _guard_metrics(request, call_next):
    if request.url.path != "/metrics":
        return await call_next(request)
    from fastapi.responses import JSONResponse

    if settings.ADMIN_METRICS_TOKEN:
        provided = request.headers.get("x-admin-token", "")
        if hmac.compare_digest(provided, settings.ADMIN_METRICS_TOKEN):
            return await call_next(request)
        return JSONResponse({"detail": "Forbidden"}, status_code=403)
    # No metrics token configured: fall back to requiring an admin JWT.
    from src.Api.utils import JWTHandler
    from src.Enums.user_type_enums import UserTypeEnum
    from src.Models.services.id_generation_service import IDGenerationService

    auth = request.headers.get("authorization", "")
    token_data = JWTHandler.decode_token(auth[7:]) if auth.startswith("Bearer ") else None
    unique_id = (token_data or {}).get("user", {}).get("unique_id", "")
    try:
        is_admin = (
            bool(token_data)
            and not token_data.get("refresh")
            and IDGenerationService.get_user_role_from_id(unique_id) == UserTypeEnum.ADMIN.value
        )
    except ValueError:
        is_admin = False
    if is_admin:
        redis_client = getattr(request.app.state, "redis", None)
        if redis_client is not None and await JWTHandler.is_token_in_blocklist(
            token_data["jti"], redis_client
        ):
            is_admin = False
    if not is_admin:
        return JSONResponse({"detail": "Forbidden"}, status_code=403)
    return await call_next(request)


# Include routers
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(lesson_router)
app.include_router(questions_exams_router)
app.include_router(teachers_info_router)
app.include_router(student_router)
