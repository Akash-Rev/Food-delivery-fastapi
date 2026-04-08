from app.repositories.promotion_repository import (
    create_promotion as db_create,
    get_promotion_by_code,
    get_all_promotions as db_get_all
)
from app.models.promotion import PromotionCreate, ApplyCoupon
from fastapi import HTTPException
from datetime import datetime, timezone

async def create_promotion(data: PromotionCreate) -> dict:
    promo_dict = data.model_dump()
    return await db_create(promo_dict)


async def validate_coupon(data: ApplyCoupon) -> dict:
    promo = await get_promotion_by_code(data.code)
    if not promo:
        raise HTTPException(status_code=404, detail="Coupon not found or inactive")

    now = datetime.now(timezone.utc)
    if now < promo["valid_from"] or now > promo["valid_until"]:
        raise HTTPException(status_code=400, detail="Coupon has expired")

    if data.order_amount < promo["min_order_amount"]:
        raise HTTPException(
            status_code=400,
            detail=f"Minimum order amount is ₹{promo['min_order_amount']}"
        )

    if promo["used_count"] >= promo["max_uses"]:
        raise HTTPException(status_code=400, detail="Coupon limit reached")

    # Calculate discount to show user before they confirm
    if promo["discount_type"] == "flat":
        discount = promo["discount_value"]
    else:
        discount = round((promo["discount_value"] / 100) * data.order_amount, 2)

    return {
        "valid":          True,
        "discount_type":  promo["discount_type"],
        "discount_value": promo["discount_value"],
        "discount_amount": discount,
        "final_amount":   round(data.order_amount - discount, 2)
    }


async def get_all_promotions() -> list:
    return await db_get_all()