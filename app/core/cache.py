import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger("app.cache")

redis_client = aioredis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=0.2,
    socket_timeout=0.2,
)

STATS_TTL = 60


def stats_key(user_id: int) -> str:
    return f"stats:{user_id}"


async def get_cached(key: str) -> Any | None:
    try:
        raw = await redis_client.get(key)
    except Exception as exc:
        logger.warning("Кеш недоступен при чтении: %s", exc)
        return None
    return json.loads(raw) if raw else None


async def set_cached(key: str, value: Any, ttl: int = STATS_TTL) -> None:
    try:
        await redis_client.set(key, json.dumps(value), ex=ttl)
    except Exception as exc:
        logger.warning("Кеш недоступен при записи: %s", exc)


async def drop_cached(key: str) -> None:
    try:
        await redis_client.delete(key)
    except Exception as exc:
        logger.warning("Кеш недоступен при удалении: %s", exc)
