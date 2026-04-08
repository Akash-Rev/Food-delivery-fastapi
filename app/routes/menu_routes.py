from fastapi import APIRouter, Depends, UploadFile, File
from app.models.menu import MenuItemCreate, MenuItemUpdate
from app.services.menu_service import (
    add_menu_item, get_menu,
    update_menu_item, delete_menu_item, upload_menu_image
)
from app.dependencies.auth import get_current_user, require_role
from app.enums import UserRole

router = APIRouter(prefix="/menu", tags=["Menu"])

# Public — customers browse menu
@router.get("/{restaurant_id}")
async def get_restaurant_menu(restaurant_id: str):
    return await get_menu(restaurant_id)

# Protected — restaurant owner only
@router.post("/")
async def add_item(
    data: MenuItemCreate,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await add_menu_item(data, owner_id=str(current_user["id"]))

@router.put("/{item_id}")
async def edit_item(
    item_id: str,
    data: MenuItemUpdate,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await update_menu_item(item_id, data, owner_id=str(current_user["id"]))
@router.delete("/{item_id}")
async def remove_item(
    item_id: str,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await delete_menu_item(item_id, owner_id=str(current_user["id"]))

@router.post("/{item_id}/image")
async def upload_image(
    item_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await upload_menu_image(item_id, file, owner_id=str(current_user["id"]))