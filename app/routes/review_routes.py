from fastapi import APIRouter, Depends, UploadFile, File
from typing import List
from app.models.review import ReviewCreate
from app.services.review_service import submit_review, get_restaurant_reviews
from app.dependencies.auth import require_role
from app.enums import UserRole

router = APIRouter(prefix="/reviews", tags=["Reviews"])

@router.post("/{order_id}")
async def post_review(
    order_id: str,
    data: ReviewCreate = Depends(),
    photos: List[UploadFile] = File(default=[]),
    current_user: dict = Depends(require_role(UserRole.customer))
):
    return await submit_review(
        data,
        order_id,
        customer_id=str(current_user["id"]),
        photos=photos
    )

@router.get("/restaurant/{restaurant_id}")
async def restaurant_reviews(restaurant_id: str):
    return await get_restaurant_reviews(restaurant_id)