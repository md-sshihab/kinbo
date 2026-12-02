
import redis.asyncio as redis

from app.core.config import get_settings


settings = get_settings()

redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    health_check_interval=30,
)


async def get_redis():
    return redis_client


async def close_redis():
    await redis_client.aclose()
