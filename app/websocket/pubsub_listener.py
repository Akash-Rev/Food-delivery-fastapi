import json
import asyncio
import redis.asyncio as aioredis
from app.core.config import config
from app.websocket.connection_manager import manager


async def listen_order_events(order_id: str):
    """
    Subscribe to Redis channel for a specific order.
    When Redis publishes an event, push it to WebSocket clients.
    """
    r = aioredis.from_url(config.REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()

    await pubsub.subscribe(f"order:{order_id}")
    print(f"Subscribed to Redis channel: order:{order_id}")

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                await manager.send_to_order(order_id, data)

                # Stop listening once order is delivered or cancelled
                if data.get("status") in ["delivered", "cancelled"]:
                    break
    finally:
        await pubsub.unsubscribe(f"order:{order_id}")
        await r.close()
        print(f"Unsubscribed from Redis channel: order:{order_id}")


async def listen_location_events(order_id: str):
    """
    Subscribe to location channel for a specific order.
    Pushes GPS coordinates to customer's map in real time.
    """
    r = aioredis.from_url(config.REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()

    await pubsub.subscribe(f"location:{order_id}")
    print(f"Subscribed to Redis channel: location:{order_id}")

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                # Add type so frontend knows what kind of update this is
                data["type"] = "location_update"
                await manager.send_to_order(order_id, data)
    finally:
        await pubsub.unsubscribe(f"location:{order_id}")
        await r.close()