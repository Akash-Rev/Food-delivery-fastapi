from app.core.database import get_reviews_collection
from datetime import datetime, timezone
from bson import ObjectId

async def create_review(data: dict) -> dict:
    collection = get_reviews_collection()
    data["photos"]     = []
    data["created_at"] = datetime.now(timezone.utc)
    result = await collection.insert_one(data)
    data["_id"] = result.inserted_id
    return data

async def get_reviews_by_restaurant(restaurant_id: str) -> list:
    collection = get_reviews_collection()
    cursor = collection.find({"restaurant_id": restaurant_id}).sort("created_at", -1)
    return await cursor.to_list(length=100)

async def get_review_by_order(order_id: str) -> dict | None:
    collection = get_reviews_collection()
    return await collection.find_one({"order_id": order_id})