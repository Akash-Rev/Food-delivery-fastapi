from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.enums import OrderStatus, PaymentStatus

# Each item in the cart
class OrderItem(BaseModel):
    menu_id: str
    item_name: str
    quantity: int
    price: float             # price at time of order (snapshot)

class OrderCreate(BaseModel):
    restaurant_id: str
    items: List[OrderItem]
    special_instructions: Optional[str] = None
    coupon_code: Optional[str] = None

class OrderStatusUpdate(BaseModel):
    order_status: OrderStatus

class OrderResponse(BaseModel):
    id: str
    customer_id: str
    restaurant_id: str
    delivery_partner_id: Optional[str] = None
    items: List[OrderItem]
    total_amount: float
    discount_amount: float
    coupon_code: Optional[str] = None
    payment_status: PaymentStatus
    order_status: OrderStatus
    special_instructions: Optional[str] = None
    created_at: datetime