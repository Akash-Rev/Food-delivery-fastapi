from fastapi import APIRouter, Depends, HTTPException
from app.models.delivery_partner import DeliveryPartnerCreate
from app.services.delivery_partner_service import register_partner, toggle_availability
from app.dependencies.auth import require_role
from app.enums import UserRole

router = APIRouter(prefix="/partners", tags=["Delivery Partners"])

@router.post("/profile")
async def create_profile(
    data: DeliveryPartnerCreate,
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await register_partner(data, user_id=str(current_user["id"]))

@router.patch("/availability")
async def set_availability(
    is_available: bool,
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await toggle_availability(str(current_user["id"]), is_available)

@router.get("/profile")
async def get_profile(
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    from app.repositories.delivery_partner_repository import get_partner_by_user_id
    partner = await get_partner_by_user_id(str(current_user["id"]))
    if not partner:
        raise HTTPException(status_code=404, detail="Profile not found")
    return partner