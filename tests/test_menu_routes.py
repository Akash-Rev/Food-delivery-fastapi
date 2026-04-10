# tests/test_menu_routes.py

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient
from fastapi import HTTPException

BASE = "/api/menu"


def fake_menu_item():
    return {
        "id": "item_001",
        "restaurant_id": "rest_123",
        "category_name": "Main Course",
        "item_name": "Butter Chicken",
        "description": "Creamy tomato curry",
        "price": 250.0,
        "is_available": True,
        "image_url": None
    }

def item_payload(**overrides):
    base = {
        "category_name": "Main Course",
        "item_name": "Butter Chicken",
        "description": "Creamy tomato curry",
        "price": 250.0,
        "is_available": True
    }
    base.update(overrides)
    return base


# ══════════════════════════════════════════════════════════════════
# PUBLIC — GET /{restaurant_id}
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_menu_success(client: AsyncClient):
    with patch("app.routes.menu_routes.get_menu", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = [fake_menu_item(), fake_menu_item()]

        response = await client.get(f"{BASE}/rest_123")

        assert response.status_code == 200
        assert len(response.json()) == 2
        mock_get.assert_called_once_with("rest_123")


@pytest.mark.asyncio
async def test_get_menu_empty(client: AsyncClient):
    with patch("app.routes.menu_routes.get_menu", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = []

        response = await client.get(f"{BASE}/rest_123")

        assert response.status_code == 200
        assert response.json() == []


# ══════════════════════════════════════════════════════════════════
# PROTECTED — POST /  (add item)
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_add_menu_item_success(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.add_menu_item", new_callable=AsyncMock) as mock_add:
        mock_add.return_value = fake_menu_item()

        response = await owner_client.post(f"{BASE}/", json=item_payload())

        assert response.status_code == 200
        assert response.json()["item_name"] == "Butter Chicken"


@pytest.mark.asyncio
async def test_add_menu_item_missing_field(owner_client: AsyncClient):
    incomplete = item_payload()
    del incomplete["item_name"]   # required field

    response = await owner_client.post(f"{BASE}/", json=incomplete)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_add_menu_item_no_restaurant(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.add_menu_item", new_callable=AsyncMock) as mock_add:
        mock_add.side_effect = HTTPException(status_code=404, detail="Restaurant not found")

        response = await owner_client.post(f"{BASE}/", json=item_payload())

        assert response.status_code == 404
        assert response.json()["detail"] == "Restaurant not found"


@pytest.mark.asyncio
async def test_add_menu_item_no_auth(client: AsyncClient):
    response = await client.post(f"{BASE}/", json=item_payload())
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# PROTECTED — PUT /{item_id}  (edit item)
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_edit_menu_item_success(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.update_menu_item", new_callable=AsyncMock) as mock_update:
        mock_update.return_value = {**fake_menu_item(), "price": 300.0}

        response = await owner_client.put(f"{BASE}/item_001", json={"price": 300.0})

        assert response.status_code == 200
        assert response.json()["price"] == 300.0


@pytest.mark.asyncio
async def test_edit_menu_item_not_found(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.update_menu_item", new_callable=AsyncMock) as mock_update:
        mock_update.side_effect = HTTPException(status_code=404, detail="Menu item not found")

        response = await owner_client.put(f"{BASE}/bad_id", json={"price": 100.0})

        assert response.status_code == 404
        assert response.json()["detail"] == "Menu item not found"


@pytest.mark.asyncio
async def test_edit_menu_item_wrong_owner(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.update_menu_item", new_callable=AsyncMock) as mock_update:
        mock_update.side_effect = HTTPException(status_code=403, detail="Not your menu item")

        response = await owner_client.put(f"{BASE}/item_001", json={"price": 100.0})

        assert response.status_code == 403


@pytest.mark.asyncio
async def test_edit_menu_item_no_auth(client: AsyncClient):
    response = await client.put(f"{BASE}/item_001", json={"price": 100.0})
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# PROTECTED — DELETE /{item_id}
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_delete_menu_item_success(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.delete_menu_item", new_callable=AsyncMock) as mock_delete:
        mock_delete.return_value = {"message": "Menu item deleted successfully"}

        response = await owner_client.delete(f"{BASE}/item_001")

        assert response.status_code == 200
        assert response.json()["message"] == "Menu item deleted successfully"


@pytest.mark.asyncio
async def test_delete_menu_item_not_found(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.delete_menu_item", new_callable=AsyncMock) as mock_delete:
        mock_delete.side_effect = HTTPException(status_code=404, detail="Menu item not found")

        response = await owner_client.delete(f"{BASE}/bad_id")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_menu_item_wrong_owner(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.delete_menu_item", new_callable=AsyncMock) as mock_delete:
        mock_delete.side_effect = HTTPException(status_code=403, detail="Not your menu item")

        response = await owner_client.delete(f"{BASE}/item_001")

        assert response.status_code == 403


@pytest.mark.asyncio
async def test_delete_menu_item_no_auth(client: AsyncClient):
    response = await client.delete(f"{BASE}/item_001")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# PROTECTED — POST /{item_id}/image
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_upload_image_success(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.upload_menu_image", new_callable=AsyncMock) as mock_upload:
        mock_upload.return_value = {"image_url": "https://cloudinary.com/image.jpg"}

        # Send a fake file using multipart form
        response = await owner_client.post(
            f"{BASE}/item_001/image",
            files={"file": ("image.jpg", b"fake_image_bytes", "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["image_url"] == "https://cloudinary.com/image.jpg"


@pytest.mark.asyncio
async def test_upload_image_item_not_found(owner_client: AsyncClient):
    with patch("app.routes.menu_routes.upload_menu_image", new_callable=AsyncMock) as mock_upload:
        mock_upload.side_effect = HTTPException(status_code=404, detail="Menu item not found")

        response = await owner_client.post(
            f"{BASE}/bad_id/image",
            files={"file": ("image.jpg", b"fake_image_bytes", "image/jpeg")}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_upload_image_no_auth(client: AsyncClient):
    response = await client.post(
        f"{BASE}/item_001/image",
        files={"file": ("image.jpg", b"fake_image_bytes", "image/jpeg")}
    )
    assert response.status_code == 401