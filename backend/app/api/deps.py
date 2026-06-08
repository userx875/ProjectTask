"""Shared API dependencies: authentication and role-based access control."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import settings
from backend.app.core.errors import ForbiddenError, UnauthorizedError
from backend.app.core.security import ACCESS_TOKEN_TYPE, decode_token
from backend.app.crud import user as user_crud
from backend.app.db.session import get_db
from backend.app.models.user import Role, User

# tokenUrl powers the "Authorize" button in Swagger UI.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login", auto_error=False
)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> User:
    """Resolve the authenticated user from a Bearer access token."""
    if not token:
        raise UnauthorizedError("Not authenticated")
    try:
        payload = decode_token(token, expected_type=ACCESS_TOKEN_TYPE)
    except JWTError:
        raise UnauthorizedError("Invalid or expired token")

    user_id = payload.get("sub")
    if user_id is None:
        raise UnauthorizedError("Invalid token payload")

    user = await user_crud.get_by_id(db, int(user_id))
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(current_user: CurrentUser) -> User:
    """Allow only admins; raises 403 otherwise."""
    if current_user.role != Role.admin:
        raise ForbiddenError("Admin privileges required")
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]
