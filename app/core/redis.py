import redis.asyncio as aioredis
from app.core.config import config

redis_client: aioredis.Redis = None

async def connect_redis():
    global redis_client
    redis_client = aioredis.from_url(
        config.REDIS_URL,
        decode_responses=True      # returns strings instead of bytes
    )
    await redis_client.ping()
    print("Redis connected successfully")

async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.close()
        print("Redis closed successfully")

def get_redis() -> aioredis.Redis:
    return redis_client