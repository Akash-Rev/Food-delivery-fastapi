# tests/test_menu_service.py

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import HTTPException
from app.services.menu_service import (
    add_menu_item,
    get_menu,
    update_menu_item,
    delete_menu_item,
    upload_menu_image
)
from app.models.menu import MenuItemCreate, MenuItemUpdate


# ── Helpers ────────────────────────────────────────────────────────────────

def make_menu_data(**overrides):
    base = {
        "category_name": "Main Course",
        "item_name": "Butter Chicken",
        "description": "Creamy tomato curry",
        "price": 250.0,
        "is_available": True
    }
    base.update(overrides)
    return MenuItemCreate(**base)


def fake_menu_item(restaurant_id="rest_123"):
    return {
        "id": "item_001",
        "restaurant_id": restaurant_id,
        "category_name": "Main Course",
        "item_name": "Butter Chicken",
        "description": "Creamy tomato curry",
        "price": 250.0,
        "is_available": True,
        "image_url": None
    }


def fake_restaurant():
    return {
        "id": "rest_123",
        "owner_id": "owner_001",
        "name": "Spice Garden"
    }


# ══════════════════════════════════════════════════════════════════
# add_menu_item
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_add_menu_item_success():
    with patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest, \
         patch("app.services.menu_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_rest.return_value = fake_restaurant()
        mock_create.return_value = fake_menu_item()

        result = await add_menu_item(make_menu_data(), owner_id="owner_001")

        assert result["id"] == "item_001"
        assert result["restaurant_id"] == "rest_123"

        # restaurant_id must be injected before saving
        call_arg = mock_create.call_args[0][0]
        assert call_arg["restaurant_id"] == "rest_123"
        assert call_arg["image_url"] is None


@pytest.mark.asyncio
async def test_add_menu_item_no_restaurant():
    """Owner without a restaurant cannot add menu items"""
    with patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest:

        mock_rest.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await add_menu_item(make_menu_data(), owner_id="owner_999")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Restaurant not found"


@pytest.mark.asyncio
async def test_add_menu_item_image_url_is_none_by_default():
    """image_url must always start as None — not set by caller"""
    with patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest, \
         patch("app.services.menu_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_rest.return_value = fake_restaurant()
        mock_create.return_value = fake_menu_item()

        await add_menu_item(make_menu_data(), owner_id="owner_001")

        call_arg = mock_create.call_args[0][0]
        assert call_arg["image_url"] is None


# ══════════════════════════════════════════════════════════════════
# get_menu
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_menu_returns_list():
    with patch("app.services.menu_service.get_menu_by_restaurant", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = [fake_menu_item(), fake_menu_item()]

        result = await get_menu("rest_123")

        assert len(result) == 2
        mock_get.assert_called_once_with("rest_123")


@pytest.mark.asyncio
async def test_get_menu_empty():
    with patch("app.services.menu_service.get_menu_by_restaurant", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = []

        result = await get_menu("rest_123")

        assert result == []


# ══════════════════════════════════════════════════════════════════
# update_menu_item
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_menu_item_success():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest, \
         patch("app.services.menu_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_item.return_value = fake_menu_item(restaurant_id="rest_123")
        mock_rest.return_value = fake_restaurant()
        mock_update.return_value = {**fake_menu_item(), "price": 300.0}

        data = MenuItemUpdate(price=300.0)
        result = await update_menu_item("item_001", data, owner_id="owner_001")

        assert result["price"] == 300.0
        mock_update.assert_called_once()


@pytest.mark.asyncio
async def test_update_menu_item_not_found():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item:

        mock_item.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await update_menu_item("bad_id", MenuItemUpdate(price=100.0), owner_id="owner_001")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Menu item not found"


@pytest.mark.asyncio
async def test_update_menu_item_wrong_owner():
    """Item belongs to rest_123 but owner_002's restaurant is rest_999"""
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest:

        mock_item.return_value = fake_menu_item(restaurant_id="rest_123")
        mock_rest.return_value = {**fake_restaurant(), "id": "rest_999"}  # different restaurant

        with pytest.raises(HTTPException) as exc_info:
            await update_menu_item("item_001", MenuItemUpdate(price=100.0), owner_id="owner_002")

        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == "Not your menu item"


@pytest.mark.asyncio
async def test_update_menu_item_owner_has_no_restaurant():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest:

        mock_item.return_value = fake_menu_item()
        mock_rest.return_value = None   # owner has no restaurant at all

        with pytest.raises(HTTPException) as exc_info:
            await update_menu_item("item_001", MenuItemUpdate(price=100.0), owner_id="owner_999")

        assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_update_menu_item_only_sends_provided_fields():
    """None fields must be stripped before passing to db_update"""
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest, \
         patch("app.services.menu_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_item.return_value = fake_menu_item()
        mock_rest.return_value = fake_restaurant()
        mock_update.return_value = fake_menu_item()

        data = MenuItemUpdate(price=199.0)   # only price set, rest are None
        await update_menu_item("item_001", data, owner_id="owner_001")

        call_arg = mock_update.call_args[0][1]
        assert "price" in call_arg
        assert "item_name" not in call_arg    # None fields excluded
        assert "description" not in call_arg


# ══════════════════════════════════════════════════════════════════
# delete_menu_item
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_delete_menu_item_success():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest, \
         patch("app.services.menu_service.db_delete", new_callable=AsyncMock) as mock_delete:

        mock_item.return_value = fake_menu_item()
        mock_rest.return_value = fake_restaurant()
        mock_delete.return_value = True

        result = await delete_menu_item("item_001", owner_id="owner_001")

        assert result["message"] == "Menu item deleted successfully"
        mock_delete.assert_called_once_with("item_001")


@pytest.mark.asyncio
async def test_delete_menu_item_not_found():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item:

        mock_item.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await delete_menu_item("bad_id", owner_id="owner_001")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Menu item not found"


@pytest.mark.asyncio
async def test_delete_menu_item_wrong_owner():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest:

        mock_item.return_value = fake_menu_item(restaurant_id="rest_123")
        mock_rest.return_value = {**fake_restaurant(), "id": "rest_999"}

        with pytest.raises(HTTPException) as exc_info:
            await delete_menu_item("item_001", owner_id="owner_002")

        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == "Not your menu item"


# ══════════════════════════════════════════════════════════════════
# upload_menu_image
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_upload_menu_image_success():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest, \
         patch("app.services.menu_service.upload_image", new_callable=AsyncMock) as mock_upload, \
         patch("app.services.menu_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_item.return_value = fake_menu_item()
        mock_rest.return_value = fake_restaurant()
        mock_upload.return_value = "https://cloudinary.com/image.jpg"
        mock_update.return_value = {**fake_menu_item(), "image_url": "https://cloudinary.com/image.jpg"}

        fake_file = MagicMock()   # simulated UploadFile

        result = await upload_menu_image("item_001", fake_file, owner_id="owner_001")

        assert result["image_url"] == "https://cloudinary.com/image.jpg"
        mock_upload.assert_called_once_with(fake_file, folder="food_delivery/menu")
        mock_update.assert_called_once_with("item_001", {"image_url": "https://cloudinary.com/image.jpg"})


@pytest.mark.asyncio
async def test_upload_menu_image_item_not_found():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item:

        mock_item.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await upload_menu_image("bad_id", MagicMock(), owner_id="owner_001")

        assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_upload_menu_image_wrong_owner():
    with patch("app.services.menu_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_item, \
         patch("app.services.menu_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_rest:

        mock_item.return_value = fake_menu_item(restaurant_id="rest_123")
        mock_rest.return_value = {**fake_restaurant(), "id": "rest_999"}

        with pytest.raises(HTTPException) as exc_info:
            await upload_menu_image("item_001", MagicMock(), owner_id="owner_002")

        assert exc_info.value.status_code == 403