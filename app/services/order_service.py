from app.repositories.order_repository import (
    create_order as db_create,
    get_order_by_id,
    get_orders_by_customer,
    get_orders_by_restaurant,
    update_order_status as db_update_status,
)
from app.repositories.menu_repository import get_menu_item_by_id
from app.models.order import OrderCreate
from app.enums import OrderStatus, PaymentStatus
from fastapi import HTTPException


async def place_order(data: OrderCreate, customer_id: str) -> dict:
    total = 0.0

    for item in data.items:
        menu_item = await get_menu_item_by_id(item.menu_id)
        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Menu item {item.menu_id} not found")
        if not menu_item["is_available"]:
            raise HTTPException(status_code=400, detail=f"{menu_item['item_name']} is not available")
        total += menu_item["price"] * item.quantity

    order_dict = {
        "customer_id":          customer_id,
        "restaurant_id":        data.restaurant_id,
        "delivery_partner_id":  None,
        "items":                [item.model_dump() for item in data.items],
        "total_amount":         round(total, 2),
        "payment_status":       PaymentStatus.paid,
        "order_status":         OrderStatus.placed,
        "special_instructions": data.special_instructions,
    }

    order = await db_create(order_dict)
    return order


async def get_order(order_id: str) -> dict:
    order = await get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


async def get_customer_orders(customer_id: str) -> list:
    return await get_orders_by_customer(customer_id)


async def get_restaurant_orders(restaurant_id: str) -> list:
    return await get_orders_by_restaurant(restaurant_id)


async def update_order_status(order_id: str, new_status: OrderStatus, user_id: str) -> dict:
    order = await get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    updated = await db_update_status(order_id, new_status.value)
    return updated