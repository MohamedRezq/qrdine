import json
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings

_pool: aioredis.ConnectionPool | None = None


def get_redis_pool() -> aioredis.ConnectionPool:
    global _pool
    if _pool is None:
        _pool = aioredis.ConnectionPool.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=20,
        )
    return _pool


def get_redis() -> aioredis.Redis:
    return aioredis.Redis(connection_pool=get_redis_pool())


async def cache_get(key: str) -> Any | None:
    r = get_redis()
    value = await r.get(key)
    if value is None:
        return None
    return json.loads(value)


async def cache_set(key: str, value: Any, ttl_seconds: int = 300) -> None:
    r = get_redis()
    await r.setex(key, ttl_seconds, json.dumps(value, default=str))


async def cache_delete(key: str) -> None:
    r = get_redis()
    await r.delete(key)


async def cache_delete_pattern(pattern: str) -> None:
    r = get_redis()
    keys = await r.keys(pattern)
    if keys:
        await r.delete(*keys)


# OTP store (5 min TTL)
async def store_otp(phone: str, otp: str) -> None:
    r = get_redis()
    await r.setex(f'otp:{phone}', 300, otp)


async def verify_otp(phone: str, otp: str) -> bool:
    r = get_redis()
    stored = await r.get(f'otp:{phone}')
    if stored == otp:
        await r.delete(f'otp:{phone}')
        return True
    return False
