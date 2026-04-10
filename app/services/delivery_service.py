from app.repositories.delivery_repository import (
    get_delivery_by_order,
    update_delivery_status as db_update,create_delivery
)
from app.repositories.order_repository import (
    get_order_by_id,
    assign_delivery_partner
)
from app.models.delivery import DeliveryUpdate
from app.enums import DeliveryStatus
from fastapi import HTTPException


async def get_delivery_status(order_id: str) -> dict:
    delivery = await get_delivery_by_order(order_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return delivery
async def accept_order(order_id: str, user_id: str) -> dict:
    # Check order exists and is ready
    order = await get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order["order_status"] != "ready":
        raise HTTPException(status_code=400, detail="Order is not ready for pickup yet")
    if order["delivery_partner_id"]:
        raise HTTPException(status_code=400, detail="Order already taken by another partner")

    # Assign partner to order
    await assign_delivery_partner(order_id, user_id)

    # Create delivery record
    delivery = await create_delivery(order_id, user_id)
    return delivery
async def update_delivery(order_id: str, data: DeliveryUpdate) -> dict:
    delivery = await get_delivery_by_order(order_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")

    updated = await db_update(order_id, data.status.value)
    return updated
