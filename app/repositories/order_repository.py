from app.core.database import get_orders_collection
from datetime import datetime, timezone
from bson import ObjectId

def serialize(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc

async def create_order(data: dict) -> dict:
    collection = get_orders_collection()
    data["created_at"] = datetime.now(timezone.utc)
    result = await collection.insert_one(data)
    doc = await collection.find_one({"_id": result.inserted_id})
    return serialize(doc)

async def get_order_by_id(order_id: str) -> dict | None:
    collection = get_orders_collection()
    doc = await collection.find_one({"_id": ObjectId(order_id)})
    return serialize(doc) if doc else None

async def get_orders_by_customer(customer_id: str) -> list:
    collection = get_orders_collection()
    cursor = collection.find({"customer_id": customer_id}).sort("created_at", -1)
    docs = await cursor.to_list(length=50)
    return [serialize(doc) for doc in docs]

async def get_orders_by_restaurant(restaurant_id: str) -> list:
    collection = get_orders_collection()
    cursor = collection.find({"restaurant_id": restaurant_id}).sort("created_at", -1)
    docs = await cursor.to_list(length=100)
    return [serialize(doc) for doc in docs]

async def update_order_status(order_id: str, status: str) -> dict | None:
    collection = get_orders_collection()
    await collection.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"order_status": status}}
    )
    return await get_order_by_id(order_id)

async def assign_delivery_partner(order_id: str, partner_id: str) -> dict | None:
    collection = get_orders_collection()
    await collection.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"delivery_partner_id": partner_id}}
    )
    return await get_order_by_id(order_id)

async def get_ready_orders() -> list:
    collection = get_orders_collection()
    query = {
        "order_status": "ready",
        "delivery_partner_id": None
    }
    cursor = collection.find(query).sort("created_at", 1)
    docs = await cursor.to_list(length=50)
    return [serialize(doc) for doc in docs]