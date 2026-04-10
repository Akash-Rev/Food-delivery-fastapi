from app.core.database import get_users_collection
from datetime import datetime, timezone
from bson import ObjectId

def serialize(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc

async def create_user(user_data: dict) -> dict:
    collection = get_users_collection()
    user_data["created_at"] = datetime.now(timezone.utc)
    result = await collection.insert_one(user_data)
    doc = await collection.find_one({"_id": result.inserted_id}) 
    return serialize(doc)

async def get_user_by_email(email: str) -> dict | None:
    collection = get_users_collection()
    doc = await collection.find_one({"email": email})
    return serialize(doc) if doc else None

async def get_user_by_id(user_id: str) -> dict | None:
    collection = get_users_collection()
    doc = await collection.find_one({"_id": ObjectId(user_id)})
    return serialize(doc) if doc else None