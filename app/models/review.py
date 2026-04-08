from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class ReviewCreate(BaseModel):
    restaurant_rating: int      # 1 to 5
    food_rating: int            # 1 to 5
    delivery_rating: int        # 1 to 5
    review_text: Optional[str] = None
    # photos uploaded separately via Cloudinary

class ReviewResponse(BaseModel):
    id: str
    order_id: str
    customer_id: str
    restaurant_id: str
    delivery_partner_id: str
    restaurant_rating: int
    food_rating: int
    delivery_rating: int
    review_text: Optional[str] = None
    photos: List[str] = []      # Cloudinary URLs
    created_at: datetime