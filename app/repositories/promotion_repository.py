from app.core.database import get_promotions_collection
from datetime import datetime, timezone
from bson import ObjectId

async def create_promotion(data: dict) -> dict:
    collection = get_promotions_collection()
    data["used_count"] = 0
    data["is_active"]  = True
    data["created_at"] = datetime.now(timezone.utc)
    result = await collection.insert_one(data)
    data["_id"] = result.inserted_id
    return data

async def get_promotion_by_code(code: str) -> dict | None:
    collection = get_promotions_collection()
    return await collection.find_one({"code": code, "is_active": True})

async def increment_used_count(code: str) -> None:
    collection = get_promotions_collection()
    await collection.update_one(
        {"code": code},
        {"$inc": {"used_count": 1}}
    )

async def get_all_promotions() -> list:
    collection = get_promotions_collection()
    cursor = collection.find({"is_active": True})
    return await cursor.to_list(length=50)