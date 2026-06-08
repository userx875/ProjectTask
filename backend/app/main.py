"""FastAPI application factory and entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1 import api_router
from backend.app.core.cache import close_cache
from backend.app.core.config import settings
from backend.app.core.errors import register_exception_handlers
from backend.app.core.logging import RequestLoggingMiddleware, configure_logging, get_logger
from backend.app.initial_data import create_first_admin

logger = get_logger("main")

API_TAGS_METADATA = [
    {"name": "Auth", "description": "Registration, login, and token refresh."},
    {"name": "Users", "description": "Profile access and admin user management."},
    {"name": "Tasks", "description": "CRUD for tasks (owner-scoped; admins see all)."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("Starting %s (%s)", settings.PROJECT_NAME, settings.ENVIRONMENT)
    try:
        await create_first_admin()
    except Exception:  # pragma: no cover - bootstrap is best-effort
        logger.exception("Admin bootstrap failed")
    yield
    await close_cache()
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        description=(
            "Scalable REST API with JWT auth, role-based access control, and "
            "Tasks CRUD. Use **Auth → /auth/login** then click **Authorize**."
        ),
        openapi_tags=API_TAGS_METADATA,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health", tags=["Health"], summary="Liveness probe")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
