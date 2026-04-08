from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class MenuItemCreate(BaseModel):
    category_name: str
    item_name: str
    description: Optional[str] = None
    price: float
    is_available: bool = True

class MenuItemUpdate(BaseModel):
    category_name: Optional[str] = None
    item_name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    is_available: Optional[bool] = None

class MenuItemResponse(BaseModel):
    id: str
    restaurant_id: str
    category_name: str
    item_name: str
    description: Optional[str] = None
    price: float
    image_url: Optional[str] = None
    is_available: bool
    created_at: datetime