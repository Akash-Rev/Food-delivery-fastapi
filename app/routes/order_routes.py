from fastapi import APIRouter, Depends
from app.models.order import OrderCreate, OrderStatusUpdate
from app.services.order_service import (
    place_order, get_order,
    get_customer_orders, get_restaurant_orders, update_order_status
)
from app.dependencies.auth import get_current_user, require_role
from app.enums import UserRole

router = APIRouter(prefix="/orders", tags=["Orders"])

# Customer places order
@router.post("/")
async def create_order(
    data: OrderCreate,
    current_user: dict = Depends(require_role(UserRole.customer))
):
    return await place_order(data, customer_id=str(current_user["id"]))

# Customer views their orders
@router.get("/my-orders")
async def my_orders(
    current_user: dict = Depends(require_role(UserRole.customer))
):
    return await get_customer_orders(customer_id=str(current_user["id"]))

# Restaurant views incoming orders
@router.get("/restaurant-orders/{restaurant_id}")
async def restaurant_orders(
    restaurant_id: str,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await get_restaurant_orders(restaurant_id)

# Get single order — customer, restaurant, or partner can view
@router.get("/{order_id}")
async def get_single_order(
    order_id: str,
    current_user: dict = Depends(get_current_user)
):
    return await get_order(order_id)

# Restaurant updates order status (confirmed, preparing, etc.)
@router.patch("/{order_id}/status")
async def change_order_status(
    order_id: str,
    data: OrderStatusUpdate,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await update_order_status(order_id, data.order_status, str(current_user["id"]))

    