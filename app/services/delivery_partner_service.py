from app.repositories.delivery_partner_repository import (
    create_delivery_partner as db_create,
    get_partner_by_user_id,
    update_partner_location as db_update_location,
    update_partner_availability as db_toggle,
)
from app.core.database import get_delivery_partners_collection
from app.models.delivery_partner import DeliveryPartnerCreate, LocationUpdate
from app.utils.cloudinary_helper import upload_document
from fastapi import HTTPException, UploadFile
from bson import ObjectId


async def register_partner(data: DeliveryPartnerCreate, user_id: str) -> dict:
    print("DEBUG vehicle_type:", data.vehicle_type)  # add this
    existing = await get_partner_by_user_id(user_id)
    if existing:
        raise HTTPException(status_code=400, detail="Partner profile already exists")

    partner_dict = data.model_dump()
    partner_dict["user_id"] = user_id
    return await db_create(partner_dict)


async def update_location(user_id: str, data: LocationUpdate) -> dict:
    partner = await get_partner_by_user_id(user_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Partner not found")
    await db_update_location(str(partner["id"]), data.latitude, data.longitude)  # ← was _id
    return {"message": "Location updated"}

async def toggle_availability(user_id: str, is_available: bool) -> dict:
    partner = await get_partner_by_user_id(user_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Partner not found")
    await db_toggle(str(partner["id"]), is_available)  # ← was _id
    return {"message": f"Availability set to {is_available}"}

async def upload_license(user_id: str, file: UploadFile) -> dict:
    partner = await get_partner_by_user_id(user_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Partner not found")
    license_url = await upload_document(file, folder="food_delivery/licenses")
    col = get_delivery_partners_collection()
    await col.update_one(
        {"_id": ObjectId(partner["id"])},  # ← was str(partner["_id"])
        {"$set": {"license_url": license_url}}
    )
    return {"license_url": license_url}




