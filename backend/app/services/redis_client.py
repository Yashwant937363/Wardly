import redis.asyncio as redis
import os

REDIS_URL = os.getenv("REDIS_URL")

if not REDIS_URL:
    raise RuntimeError("REDIS_URL environment variable is not set")

redis_client = redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=None,
)

async def check_redis_connection() -> bool:
    try:
        await redis_client.ping()
        return True
    except redis.RedisError:
        return False

async def close_redis():
    await redis_client.aclose()