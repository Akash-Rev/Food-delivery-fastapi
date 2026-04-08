from app.core.redis import get_redis

# ─────────────────────────────────────────
# 1. TOKEN BLACKLIST
# ─────────────────────────────────────────

async def blacklist_token(token: str, expire_seconds: int = 3600) -> None:
    r = get_redis()
    await r.setex(f"blacklist:{token}", expire_seconds, "true")

async def is_token_blacklisted(token: str) -> bool:
    r = get_redis()
    value = await r.get(f"blacklist:{token}")
    return value is not None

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



async def publish_order_event(order_id: str, event: dict) -> None:
    import json
    r = get_redis()
    await r.publish(f"order:{order_id}", json.dumps(event))


async def publish_location_event(order_id: str, lat: float, lng: float) -> None:
    import json
    r = get_redis()
    payload = {"latitude": lat, "longitude": lng}
    await r.publish(f"location:{order_id}", json.dumps(payload))


async def publish_restaurant_event(restaurant_id: str, event: dict) -> None:
    """Notify restaurant dashboard when new order arrives."""
    import json
    r = get_redis()
    await r.publish(f"restaurant:{restaurant_id}", json.dumps(event))