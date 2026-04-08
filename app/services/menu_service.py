import cloudinary
import cloudinary.uploader
from app.core.config import config
from app.repositories.menu_repository import (
    create_menu_item as db_create,
    get_menu_by_restaurant,
    get_menu_item_by_id,
    update_menu_item as db_update,
    delete_menu_item as db_delete
)
from app.repositories.restaurant_repository import get_restaurant_by_owner
from app.models.menu import MenuItemCreate, MenuItemUpdate
from app.utils.cloudinary_helper import upload_image
from fastapi import HTTPException, UploadFile


async def add_menu_item(data: MenuItemCreate, owner_id: str) -> dict:
    restaurant = await get_restaurant_by_owner(owner_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    item_dict = data.model_dump()
    item_dict["restaurant_id"] = str(restaurant["id"])
    item_dict["image_url"]     = None
    return await db_create(item_dict)


async def get_menu(restaurant_id: str) -> list:
    return await get_menu_by_restaurant(restaurant_id)


async def update_menu_item(item_id: str, data: MenuItemUpdate, owner_id: str) -> dict:
    item = await get_menu_item_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    restaurant = await get_restaurant_by_owner(owner_id)
    if not restaurant or item["restaurant_id"] != str(restaurant["id"]):
        raise HTTPException(status_code=403, detail="Not your menu item")

    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    return await db_update(item_id, update_data)


async def delete_menu_item(item_id: str, owner_id: str) -> dict:
    item = await get_menu_item_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    restaurant = await get_restaurant_by_owner(owner_id)
    if not restaurant or item["restaurant_id"] != str(restaurant["id"]):
        raise HTTPException(status_code=403, detail="Not your menu item")

    await db_delete(item_id)
    return {"message": "Menu item deleted successfully"}


async def upload_menu_image(item_id: str, file: UploadFile, owner_id: str) -> dict:
    item = await get_menu_item_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    restaurant = await get_restaurant_by_owner(owner_id)
    if not restaurant or item["restaurant_id"] != str(restaurant["id"]):
        raise HTTPException(status_code=403, detail="Not your menu item")

    # Use helper
    image_url = await upload_image(file, folder="food_delivery/menu")
    await db_update(item_id, {"image_url": image_url})
    return {"image_url": image_url}