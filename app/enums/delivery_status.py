from enum import Enum

class DeliveryStatus(str, Enum):
    assigned  = "assigned"
    picked_up = "picked_up"
    delivered = "delivered"
    cancelled = "cancelled"