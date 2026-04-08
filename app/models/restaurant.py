from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class RestaurantCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str
    address: str
    city: str
    latitude: float
    longitude: float
    cuisine_type: str
    delivery_time_in_minutes: int

class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    cuisine_type: Optional[str] = None
    delivery_time_in_minutes: Optional[int] = None
    is_open: Optional[bool] = None

class RestaurantResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    email: str
    phone: str
    address: str
    city: str
    latitude: float
    longitude: float
    cuisine_type: str
    rating: float
    delivery_time_in_minutes: int
    is_open: bool
    created_at: datetime