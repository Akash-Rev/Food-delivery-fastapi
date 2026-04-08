from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.enums import DiscountType

class PromotionCreate(BaseModel):
    code: str
    discount_type: DiscountType
    discount_value: float
    min_order_amount: float
    max_uses: int
    valid_from: datetime
    valid_until: datetime

# What client sends to apply a coupon at checkout
class ApplyCoupon(BaseModel):
    code: str
    order_amount: float

class PromotionResponse(BaseModel):
    id: str
    code: str
    discount_type: DiscountType
    discount_value: float
    min_order_amount: float
    max_uses: int
    used_count: int
    valid_from: datetime
    valid_until: datetime
    is_active: bool
    created_at: datetime