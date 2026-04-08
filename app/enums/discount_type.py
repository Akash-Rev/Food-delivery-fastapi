from enum import Enum

class DiscountType(str, Enum):
    flat       = "flat"
    percentage = "percentage"