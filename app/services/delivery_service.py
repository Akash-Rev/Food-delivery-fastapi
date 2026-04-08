from app.repositories.delivery_repository import (
    get_delivery_by_order,
    update_delivery_status as db_update
)
from app.models.delivery import DeliveryUpdate
from app.utils.redis_helper import publish_order_event, publish_location_event
from app.enums import DeliveryStatus
from fastapi import HTTPException


async def get_delivery_status(order_id: str) -> dict:
    delivery = await get_delivery_by_order(order_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return delivery


async def update_delivery(order_id: str, data: DeliveryUpdate) -> dict:
    delivery = await get_delivery_by_order(order_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")

    updated = await db_update(
        order_id,
        data.status.value,
        data.current_latitude,
        data.current_longitude
    )

    # Publish delivery status event
    await publish_order_event(order_id, {
        "order_id": order_id,
        "status":   data.status.value,
        "message":  f"Delivery is now {data.status.value}"
    })

    # If location provided, publish location event separately
    if data.current_latitude and data.current_longitude:
        await publish_location_event(
            order_id,
            data.current_latitude,
            data.current_longitude
        )

    return updated
