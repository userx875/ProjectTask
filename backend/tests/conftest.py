"""Pytest fixtures: in-memory SQLite DB and an httpx test client.

Caching is disabled and the DB is swapped for SQLite so the suite runs without
Postgres or Redis.
"""
from __future__ import annotations

import os

# Configure settings BEFORE importing the app modules.
os.environ.setdefault("CACHE_ENABLED", "false")
os.environ.setdefault("JWT_SECRET", "test-secret-key-at-least-32-characters-long")

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base, import_models
from backend.app.db.session import get_db
from backend.app.main import create_app

import_models()


@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_engine):
    TestSession = async_sessionmaker(
        bind=db_engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_get_db():
        async with TestSession() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# --- helpers ---------------------------------------------------------------
API = "/api/v1"


async def register_and_login(client: AsyncClient, email: str, password: str) -> str:
    await client.post(
        f"{API}/auth/register", json={"email": email, "password": password}
    )
    resp = await client.post(
        f"{API}/auth/login", json={"email": email, "password": password}
    )
    return resp.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
