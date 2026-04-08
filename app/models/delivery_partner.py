from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.enums import VehicleType


class DeliveryPartnerCreate(BaseModel):
    vehicle_type: VehicleType
  
class LocationUpdate(BaseModel):
    latitude: float
    longitude: float

class DeliveryPartnerResponse(BaseModel):
    id: str
    user_id: str
    vehicle_type: VehicleType
    is_available: bool
    current_latitude: Optional[float] = None
    current_longitude: Optional[float] = None
    rating: float
    total_earnings: float
    license_url: Optional[str] = None
    created_at: datetime
