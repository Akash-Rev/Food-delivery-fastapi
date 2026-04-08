from fastapi import APIRouter, Depends
from app.models.promotion import PromotionCreate, ApplyCoupon
from app.services.promotion_service import (
    create_promotion, validate_coupon, get_all_promotions
)
from app.dependencies.auth import get_current_user, require_role
from app.enums import UserRole

router = APIRouter(prefix="/promotions", tags=["Promotions"])

# Admin/restaurant owner creates promotion
@router.post("/")
async def add_promotion(
    data: PromotionCreate,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await create_promotion(data)

# Customer validates coupon before placing order
@router.post("/validate")
async def check_coupon(
    data: ApplyCoupon,
    current_user: dict = Depends(require_role(UserRole.customer))
):
    return await validate_coupon(data)

# List all active promotions
@router.get("/")
async def list_promotions(
    current_user: dict = Depends(get_current_user)
):
    return await get_all_promotions()