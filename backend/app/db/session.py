"""Request-scoped database session dependency."""
from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.base import SessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a session and ensure it is closed after the request."""
    async with SessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
