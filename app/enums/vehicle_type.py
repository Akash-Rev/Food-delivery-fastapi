from enum import Enum

class VehicleType(str, Enum):
    bicycle    = "bicycle"
    motorcycle = "motorcycle"
    scooter    = "scooter"
    car        = "car"