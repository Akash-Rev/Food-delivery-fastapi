from enum import Enum

class OrderStatus(str, Enum):
    placed           = "placed"
    confirmed        = "confirmed"
    preparing        = "preparing"
    ready            = "ready"
    picked_up        = "picked_up"
    out_for_delivery = "out_for_delivery"
    delivered        = "delivered"
    cancelled        = "cancelled"
    failed           = "failed"