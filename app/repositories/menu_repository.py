from app.core.database import get_menus_collection
from datetime import datetime, timezone
from bson import ObjectId

def serialize(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc

async def create_menu_item(data: dict) -> dict:
    collection = get_menus_collection()
    data["created_at"] = datetime.now(timezone.utc)
    result = await collection.insert_one(data)
    doc = await collection.find_one({"_id": result.inserted_id})
    return serialize(doc)

async def get_menu_by_restaurant(restaurant_id: str) -> list:
    collection = get_menus_collection()
    cursor = collection.find({"restaurant_id": restaurant_id})
    docs = await cursor.to_list(length=200)
    return [serialize(doc) for doc in docs]

async def get_menu_item_by_id(item_id: str) -> dict | None:
    collection = get_menus_collection()
    doc = await collection.find_one({"_id": ObjectId(item_id)})
    return serialize(doc) if doc else None

async def update_menu_item(item_id: str, update_data: dict) -> dict | None:
    collection = get_menus_collection()
    await collection.update_one(
        {"_id": ObjectId(item_id)},
        {"$set": update_data}
    )
    return await get_menu_item_by_id(item_id)

async def delete_menu_item(item_id: str) -> bool:
    collection = get_menus_collection()
    result = await collection.delete_one({"_id": ObjectId(item_id)})
    return result.deleted_count == 1