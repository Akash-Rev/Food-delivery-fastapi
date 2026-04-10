from app.core.database import get_deliveries_collection
from datetime import datetime, timezone
from bson import ObjectId

def serialize(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc
    

async def get_delivery_by_order(order_id: str) -> dict | None:
    collection = get_deliveries_collection()
    doc = await collection.find_one({"order_id": order_id})
    return serialize(doc) if doc else None
async def get_active_delivery_by_partner(user_id: str) -> dict | None:
    from app.repositories.delivery_partner_repository import get_partner_by_user_id
    partner = await get_partner_by_user_id(user_id)
    if not partner:
        return None

    collection = get_deliveries_collection()
    doc = await collection.find_one({
        "partner_id": partner["id"],
        "status": {"$in": ["assigned", "picked_up"]}
    })
    return serialize(doc) if doc else None

async def update_delivery_status(order_id: str, status: str) -> dict | None:
    collection = get_deliveries_collection()
    update = {"status": status}
    if status == "picked_up":
        update["pickup_time"] = datetime.now(timezone.utc)
    if status == "delivered":
        update["delivered_time"] = datetime.now(timezone.utc)
    await collection.update_one({"order_id": order_id}, {"$set": update})
    return await get_delivery_by_order(order_id)

async def create_delivery(order_id: str, partner_id: str) -> dict:
    collection = get_deliveries_collection()
    data = {
        "order_id":       order_id,
        "partner_id":     partner_id,
        "status":         "assigned",
        "pickup_time":    None,
        "delivered_time": None,
        "created_at":     datetime.now(timezone.utc)
    }
    result = await collection.insert_one(data)
    doc = await collection.find_one({"_id": result.inserted_id})
    return serialize(doc)