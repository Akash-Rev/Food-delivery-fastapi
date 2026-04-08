from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.enums import DeliveryStatus

class DeliveryUpdate(BaseModel):
    status: DeliveryStatus
    current_latitude: Optional[float] = None
    current_longitude: Optional[float] = None

class DeliveryResponse(BaseModel):
    id: str
    order_id: str
    partner_id: str
    status: DeliveryStatus
    current_latitude: Optional[float] = None
    current_longitude: Optional[float] = None
    pickup_time: Optional[datetime] = None
    delivered_time: Optional[datetime] = None
    created_at: datetime