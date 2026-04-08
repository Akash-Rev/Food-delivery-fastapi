from fastapi import APIRouter, Depends, HTTPException
from app.models.delivery import DeliveryUpdate
from app.services.delivery_service import get_delivery_status, update_delivery
from app.dependencies.auth import get_current_user, require_role
from app.enums import UserRole

router = APIRouter(prefix="/delivery", tags=["Delivery"])

@router.get("/active")
async def get_active_delivery(
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    from app.repositories.delivery_repository import get_active_delivery_by_partner
    delivery = await get_active_delivery_by_partner(str(current_user["id"]))
    if not delivery:
        raise HTTPException(status_code=404, detail="No active delivery")
    return delivery


@router.get("/{order_id}")
async def track_delivery(
    order_id: str,
    current_user: dict = Depends(get_current_user)
):
    return await get_delivery_status(order_id)

# Only delivery partner updates delivery status + location
@router.patch("/{order_id}")
async def update_delivery_status(
    order_id: str,
    data: DeliveryUpdate,
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await update_delivery(order_id, data)

