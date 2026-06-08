"""API v1 router aggregator.

Adding a new module is a one-line `include_router` call here.
"""
from fastapi import APIRouter

from backend.app.api.v1 import auth, tasks, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(tasks.router)
