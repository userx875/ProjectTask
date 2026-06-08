"""User endpoints: self profile and admin user management."""
from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.api.deps import AdminUser, CurrentUser, DbSession
from backend.app.core.errors import NotFoundError
from backend.app.crud import user as user_crud
from backend.app.schemas.user import RoleUpdate, UserRead

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead, summary="Get the current user's profile")
async def read_me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)


@router.get(
    "",
    response_model=list[UserRead],
    summary="List all users (admin only)",
)
async def list_users(
    db: DbSession,
    _admin: AdminUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> list[UserRead]:
    users = await user_crud.list_users(db, skip=skip, limit=limit)
    return [UserRead.model_validate(u) for u in users]


@router.patch(
    "/{user_id}/role",
    response_model=UserRead,
    summary="Change a user's role (admin only)",
)
async def update_role(
    user_id: int, data: RoleUpdate, db: DbSession, _admin: AdminUser
) -> UserRead:
    user = await user_crud.get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    user = await user_crud.set_role(db, user, data.role)
    return UserRead.model_validate(user)
