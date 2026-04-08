from app.core.database import get_delivery_partners_collection
from datetime import datetime, timezone
from bson import ObjectId

def serialize(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc

async def create_delivery_partner(data: dict) -> dict:
    collection = get_delivery_partners_collection()
    data["is_available"]      = False
    data["current_latitude"]  = None
    data["current_longitude"] = None
    data["rating"]            = 0.0
    data["total_earnings"]    = 0.0
    data["license_url"]       = None
    data["created_at"]        = datetime.now(timezone.utc)
    result = await collection.insert_one(data)
    doc = await collection.find_one({"_id": result.inserted_id})
    return serialize(doc)

async def get_partner_by_user_id(user_id: str) -> dict | None:
    collection = get_delivery_partners_collection()
    doc = await collection.find_one({"user_id": user_id})
    return serialize(doc) if doc else None

async def get_partner_by_id(partner_id: str) -> dict | None:
    collection = get_delivery_partners_collection()
    doc = await collection.find_one({"_id": ObjectId(partner_id)})
    return serialize(doc) if doc else None

async def update_partner_location(partner_id: str, lat: float, lng: float) -> None:
    collection = get_delivery_partners_collection()
    await collection.update_one(
        {"_id": ObjectId(partner_id)},
        {"$set": {"current_latitude": lat, "current_longitude": lng}}
    )

async def update_partner_availability(partner_id: str, is_available: bool) -> None:
    collection = get_delivery_partners_collection()
    await collection.update_one(
        {"_id": ObjectId(partner_id)},
        {"$set": {"is_available": is_available}}
    )

async def get_available_partners() -> list:
    collection = get_delivery_partners_collection()
    cursor = collection.find({"is_available": True})
    docs = await cursor.to_list(length=50)
    return [serialize(doc) for doc in docs]

async def update_partner_earnings(partner_id: str, amount: float) -> None:
    collection = get_delivery_partners_collection()
    await collection.update_one(
        {"_id": ObjectId(partner_id)},
        {"$inc": {"total_earnings": amount}}
    )