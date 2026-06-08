"""Authentication endpoints: register, login, refresh."""
from __future__ import annotations

from fastapi import APIRouter, status
from jose import JWTError

from backend.app.api.deps import DbSession
from backend.app.core.errors import ConflictError, UnauthorizedError
from backend.app.core.security import (
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from backend.app.crud import user as user_crud
from backend.app.schemas.user import (
    RefreshRequest,
    Token,
    UserCreate,
    UserLogin,
    UserRead,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


def _issue_tokens(user_id: int, role: str) -> Token:
    return Token(
        access_token=create_access_token(user_id, role),
        refresh_token=create_refresh_token(user_id),
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(data: UserCreate, db: DbSession) -> UserRead:
    existing = await user_crud.get_by_email(db, str(data.email).lower())
    if existing is not None:
        raise ConflictError("Email already registered")
    user = await user_crud.create_user(db, data)
    return UserRead.model_validate(user)


@router.post("/login", response_model=Token, summary="Log in and receive JWT tokens")
async def login(data: UserLogin, db: DbSession) -> Token:
    user = await user_crud.get_by_email(db, str(data.email).lower())
    if user is None or not verify_password(data.password, user.hashed_password):
        raise UnauthorizedError("Incorrect email or password")
    if not user.is_active:
        raise UnauthorizedError("User account is inactive")
    return _issue_tokens(user.id, user.role.value)


@router.post(
    "/refresh", response_model=Token, summary="Exchange a refresh token for new tokens"
)
async def refresh(data: RefreshRequest, db: DbSession) -> Token:
    try:
        payload = decode_token(data.refresh_token, expected_type=REFRESH_TOKEN_TYPE)
    except JWTError:
        raise UnauthorizedError("Invalid or expired refresh token")

    user = await user_crud.get_by_id(db, int(payload["sub"]))
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return _issue_tokens(user.id, user.role.value)
