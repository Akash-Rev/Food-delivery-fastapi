from app.repositories.review_repository import (
    create_review as db_create,
    get_reviews_by_restaurant,
    get_review_by_order
)
from app.repositories.order_repository import get_order_by_id
from app.repositories.restaurant_repository import get_restaurant_by_id, update_restaurant
from app.models.review import ReviewCreate
from app.utils.cloudinary_helper import upload_review_photos
from fastapi import HTTPException, UploadFile
from typing import List


async def submit_review(
    data: ReviewCreate,
    order_id: str,
    customer_id: str,
    photos: List[UploadFile] = []       # optional photos
) -> dict:

    order = await get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order["customer_id"] != customer_id:
        raise HTTPException(status_code=403, detail="Not your order")

    existing = await get_review_by_order(order_id)
    if existing:
        raise HTTPException(status_code=400, detail="Review already submitted")

    # Upload photos if provided
    photo_urls = []
    if photos:
        photo_urls = await upload_review_photos(photos, folder="food_delivery/reviews")

    review_dict = data.model_dump()
    review_dict["order_id"]            = order_id
    review_dict["customer_id"]         = customer_id
    review_dict["restaurant_id"]       = order["restaurant_id"]
    review_dict["delivery_partner_id"] = order.get("delivery_partner_id")
    review_dict["photos"]              = photo_urls

    review = await db_create(review_dict)
    await _update_restaurant_rating(order["restaurant_id"])
    return review


async def get_restaurant_reviews(restaurant_id: str) -> list:
    return await get_reviews_by_restaurant(restaurant_id)


async def _update_restaurant_rating(restaurant_id: str) -> None:
    reviews = await get_reviews_by_restaurant(restaurant_id)
    if not reviews:
        return
    avg = sum(r["restaurant_rating"] for r in reviews) / len(reviews)
    await update_restaurant(restaurant_id, {"rating": round(avg, 1)})