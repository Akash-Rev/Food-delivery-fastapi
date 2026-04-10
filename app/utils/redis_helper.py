from app.core.redis import get_redis


async def is_rate_limited(identifier: str, max_requests: int = 100, window_seconds: int = 60) -> bool:
    r = get_redis()
    key = f"rate_limit:{identifier}"
    count = await r.get(key)

    if count is None:
        await r.setex(key, window_seconds, 1)
        return False

    if int(count) >= max_requests:
        return True

    await r.incr(key)
    return False