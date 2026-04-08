from app.repositories.order_repository import (
    create_order as db_create,
    get_order_by_id,
    get_orders_by_customer,
    get_orders_by_restaurant,
    update_order_status as db_update_status,
    assign_delivery_partner
)
from app.utils.redis_helper import publish_order_event, publish_restaurant_event
from app.repositories.menu_repository import get_menu_item_by_id
from app.repositories.promotion_repository import get_promotion_by_code, increment_used_count
from app.repositories.delivery_repository import create_delivery
from app.repositories.delivery_partner_repository import get_available_partners
from app.utils.redis_helper import publish_order_event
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

    discount = 0.0
    if data.coupon_code:
        promo = await get_promotion_by_code(data.coupon_code)
        if not promo:
            raise HTTPException(status_code=400, detail="Invalid or expired coupon")
        if total < promo["min_order_amount"]:
            raise HTTPException(status_code=400, detail=f"Minimum order amount is ₹{promo['min_order_amount']}")
        if promo["used_count"] >= promo["max_uses"]:
            raise HTTPException(status_code=400, detail="Coupon usage limit reached")

        if promo["discount_type"] == "flat":
            discount = promo["discount_value"]
        else:
            discount = round((promo["discount_value"] / 100) * total, 2)

        await increment_used_count(data.coupon_code)

    order_dict = {
        "customer_id":          customer_id,
        "restaurant_id":        data.restaurant_id,
        "delivery_partner_id":  None,
        "items":                [item.model_dump() for item in data.items],
        "total_amount":         round(total - discount, 2),
        "discount_amount":      discount,
        "coupon_code":          data.coupon_code,
        "payment_status":       PaymentStatus.paid,
        "order_status":         OrderStatus.placed,
        "special_instructions": data.special_instructions,
    }

    order = await db_create(order_dict)
    order_id = order["id"]

    # Publish placed event
    await publish_restaurant_event(data.restaurant_id, {
    "type":       "new_order",
    "order_id":   order_id,
    "message":    "New order received",
    "total":      order_dict["total_amount"]
})
    partners = await get_available_partners()
    if partners:
        partner_id = partners[0]["id"]
        await assign_delivery_partner(order_id, partner_id)
        await create_delivery(order_id, partner_id)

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

    # Publish status change event — WebSocket picks this up
    await publish_order_event(order_id, {
        "order_id": order_id,
        "status":   new_status.value,
        "message":  f"Order is now {new_status.value}"
    })

    return updated