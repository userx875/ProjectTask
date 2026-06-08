"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven settings.

    Values are read from a `.env` file (see `.env.example`) or the process
    environment. Anything secret (JWT_SECRET, DB password) must be overridden
    in real deployments.
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- App ---
    PROJECT_NAME: str = "Tasks API"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # --- Database ---
    # Async SQLAlchemy URL. Defaults to a local Postgres; tests override with sqlite.
    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/tasksdb"
    )

    # --- JWT ---
    JWT_SECRET: str = "change-me-in-production-please-32+chars-long"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # --- Redis cache ---
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL_SECONDS: int = 30
    CACHE_ENABLED: bool = True

    # --- CORS ---
    # Comma-separated list of allowed origins. Kept as a string so the env
    # source does not attempt to JSON-decode it; use `cors_origins` for the list.
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # --- Bootstrap admin (optional) ---
    FIRST_ADMIN_EMAIL: str | None = None
    FIRST_ADMIN_PASSWORD: str | None = None

    @property
    def cors_origins(self) -> list[str]:
        """Parsed list of allowed CORS origins."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
