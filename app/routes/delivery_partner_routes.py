from fastapi import APIRouter, Depends, UploadFile, File
from app.models.delivery_partner import DeliveryPartnerCreate, LocationUpdate
from app.services.delivery_partner_service import (
    register_partner, update_location,
    toggle_availability, upload_license
)
from app.dependencies.auth import require_role
from app.enums import UserRole

router = APIRouter(prefix="/partners", tags=["Delivery Partners"])

# Complete partner profile after registration
@router.post("/profile")
async def create_profile(
    data: DeliveryPartnerCreate,
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await register_partner(data, user_id=str(current_user["id"]))

@router.patch("/location")
async def update_gps(
    data: LocationUpdate,
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await update_location(str(current_user["id"]), data)

# Toggle online/offline
@router.patch("/availability")
async def set_availability(
    is_available: bool,
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await toggle_availability(str(current_user["id"]), is_available)

# Upload license document
@router.post("/license")
async def upload_license_doc(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    return await upload_license(str(current_user["id"]), file)

@router.get("/profile")
async def get_profile(
    current_user: dict = Depends(require_role(UserRole.delivery_partner))
):
    from app.repositories.delivery_partner_repository import get_partner_by_user_id
    partner = await get_partner_by_user_id(str(current_user["id"]))
    if not partner:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Profile not found")
    return partner