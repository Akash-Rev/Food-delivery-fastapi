from enum import Enum

class UserRole(str, Enum):
    customer           = "customer"
    restaurant_owner   = "restaurant_owner"
    delivery_partner   = "delivery_partner"