"""SQLAlchemy async engine, session factory, and declarative Base."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from backend.app.core.config import settings


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""


# `future=True` is implied in SQLAlchemy 2.x. pool_pre_ping guards against
# stale connections in long-running deployments.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


# Import models here so Alembic's autogenerate and create_all see them.
def import_models() -> None:
    """Side-effect import to register all models on `Base.metadata`."""
    from backend.app.models import task, user  # noqa: F401
