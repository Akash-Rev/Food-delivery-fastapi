from app.core.database import get_restaurants_collection
from datetime import datetime, timezone
from bson import ObjectId

def serialize(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc

async def create_restaurant(data: dict) -> dict:
    collection = get_restaurants_collection()
    data["rating"]     = 0.0
    data["is_open"]    = True
    data["created_at"] = datetime.now(timezone.utc)
    result = await collection.insert_one(data)
    doc = await collection.find_one({"_id": result.inserted_id})
    return serialize(doc)

async def get_restaurant_by_id(restaurant_id: str) -> dict | None:
    collection = get_restaurants_collection()
    doc = await collection.find_one({"_id": ObjectId(restaurant_id)})
    return serialize(doc) if doc else None

async def get_restaurant_by_owner(owner_id: str) -> dict | None:
    collection = get_restaurants_collection()
    doc = await collection.find_one({"owner_id": owner_id})
    return serialize(doc) if doc else None

async def get_all_restaurants(city: str = None, cuisine: str = None) -> list:
    collection = get_restaurants_collection()
    query = {}
    if city:
        query["city"] = {"$regex": city, "$options": "i"}
    if cuisine:
        query["cuisine_type"] = {"$regex": cuisine, "$options": "i"}
    cursor = collection.find(query)
    docs = await cursor.to_list(length=100)
    return [serialize(doc) for doc in docs]

async def update_restaurant(restaurant_id: str, update_data: dict) -> dict | None:
    collection = get_restaurants_collection()
    await collection.update_one(
        {"_id": ObjectId(restaurant_id)},
        {"$set": update_data}
    )
    return await get_restaurant_by_id(restaurant_id)