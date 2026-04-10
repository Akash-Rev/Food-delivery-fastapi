from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.enums import DeliveryStatus

class DeliveryUpdate(BaseModel):
    status: DeliveryStatus
  

class DeliveryResponse(BaseModel):
    id: str
    order_id: str
    partner_id: str
    status: DeliveryStatus
    pickup_time: Optional[datetime] = None
    delivered_time: Optional[datetime] = None
    created_at: datetime