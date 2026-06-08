"""Redis cache helpers with graceful degradation.

If Redis is unavailable or caching is disabled, all helpers become no-ops so the
API keeps serving from the database.
"""
from __future__ import annotations

import json
from typing import Any

import redis.asyncio as aioredis

from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger("cache")

_client: aioredis.Redis | None = None


def get_client() -> aioredis.Redis | None:
    """Return a lazily-created Redis client, or None if caching is disabled."""
    global _client
    if not settings.CACHE_ENABLED:
        return None
    if _client is None:
        _client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _client


async def cache_get(key: str) -> Any | None:
    """Return a decoded cached value, or None on miss/error."""
    client = get_client()
    if client is None:
        return None
    try:
        raw = await client.get(key)
    except Exception as exc:  # pragma: no cover - network failure path
        logger.warning("cache get failed: %s", exc)
        return None
    if raw is None:
        return None
    return json.loads(raw)


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    """Store a JSON-serialisable value with a TTL (defaults to settings)."""
    client = get_client()
    if client is None:
        return
    try:
        await client.set(
            key, json.dumps(value, default=str), ex=ttl or settings.CACHE_TTL_SECONDS
        )
    except Exception as exc:  # pragma: no cover - network failure path
        logger.warning("cache set failed: %s", exc)


async def cache_delete_prefix(prefix: str) -> None:
    """Invalidate all keys starting with `prefix` (used on writes)."""
    client = get_client()
    if client is None:
        return
    try:
        async for key in client.scan_iter(match=f"{prefix}*"):
            await client.delete(key)
    except Exception as exc:  # pragma: no cover - network failure path
        logger.warning("cache invalidation failed: %s", exc)


async def close_cache() -> None:
    """Close the Redis connection on shutdown."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
