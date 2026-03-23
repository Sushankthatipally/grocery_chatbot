from functools import lru_cache
import os

import redis.asyncio as redis
from redis.asyncio import Redis


def _redis_url() -> str:
    return os.getenv("REDIS_URL", "redis://localhost:6379/0")


@lru_cache(maxsize=1)
def redis_client() -> Redis:
    return redis.from_url(_redis_url(), decode_responses=True)


async def init_redis() -> None:
    try:
        await redis_client().ping()
    except Exception:
        return


async def close_redis() -> None:
    try:
        await redis_client().aclose()
    except Exception:
        return
    finally:
        redis_client.cache_clear()
