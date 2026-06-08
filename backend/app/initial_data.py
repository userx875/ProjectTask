"""Optionally bootstrap a first admin user from environment variables.

Run on startup; safe to call repeatedly (it is idempotent).
"""
from __future__ import annotations

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.crud import user as user_crud
from backend.app.db.base import SessionLocal
from backend.app.models.user import Role
from backend.app.schemas.user import UserCreate

logger = get_logger("bootstrap")


async def create_first_admin() -> None:
    """Create the configured admin account if it does not already exist."""
    if not settings.FIRST_ADMIN_EMAIL or not settings.FIRST_ADMIN_PASSWORD:
        return
    async with SessionLocal() as db:
        existing = await user_crud.get_by_email(
            db, settings.FIRST_ADMIN_EMAIL.lower()
        )
        if existing is not None:
            return
        await user_crud.create_user(
            db,
            UserCreate(
                email=settings.FIRST_ADMIN_EMAIL,
                password=settings.FIRST_ADMIN_PASSWORD,
                full_name="Administrator",
            ),
            role=Role.admin,
        )
        logger.info("Created bootstrap admin: %s", settings.FIRST_ADMIN_EMAIL)
