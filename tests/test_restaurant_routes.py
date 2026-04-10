# tests/test_restaurant_routes.py

import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from fastapi import HTTPException

BASE = "/api/restaurants"


def fake_owner():
    return {"id": "owner_001", "email": "owner@example.com", "role": "restaurant_owner"}

def fake_restaurant():
    return {
        "id": "rest_123",
        "owner_id": "owner_001",
        "name": "Spice Garden",
        "email": "spice@example.com",
        "phone": "9876543210",
        "address": "12 Main Street",
        "city": "Chennai",
        "cuisine_type": "Indian",
        "delivery_time_in_minutes": 30,
        "rating": 0.0,
        "is_open": True,
    }

def create_payload(**overrides):
    base = {
        "name": "Spice Garden",
        "email": "spice@example.com",
        "phone": "9876543210",
        "address": "12 Main Street",
        "city": "Chennai",
        "cuisine_type": "Indian",
        "delivery_time_in_minutes": 30
    }
    base.update(overrides)
    return base


# ══════════════════════════════════════════════════════════════════
# PUBLIC ROUTES — use plain client
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_browse_restaurants_no_filter(client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_all_restaurants", new_callable=AsyncMock) as mock_all:
        mock_all.return_value = [fake_restaurant()]

        response = await client.get(f"{BASE}/")

        assert response.status_code == 200
        assert len(response.json()) == 1
        mock_all.assert_called_once_with(city=None, cuisine=None)


@pytest.mark.asyncio
async def test_browse_restaurants_with_filters(client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_all_restaurants", new_callable=AsyncMock) as mock_all:
        mock_all.return_value = [fake_restaurant()]

        response = await client.get(f"{BASE}/", params={"city": "Chennai", "cuisine": "Indian"})

        assert response.status_code == 200
        mock_all.assert_called_once_with(city="Chennai", cuisine="Indian")


@pytest.mark.asyncio
async def test_browse_restaurants_empty_result(client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_all_restaurants", new_callable=AsyncMock) as mock_all:
        mock_all.return_value = []

        response = await client.get(f"{BASE}/")

        assert response.status_code == 200
        assert response.json() == []


@pytest.mark.asyncio
async def test_get_one_restaurant_success(client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_restaurant", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = fake_restaurant()

        response = await client.get(f"{BASE}/rest_123")

        assert response.status_code == 200
        assert response.json()["id"] == "rest_123"


@pytest.mark.asyncio
async def test_get_one_restaurant_not_found(client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_restaurant", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = HTTPException(status_code=404, detail="Restaurant not found")

        response = await client.get(f"{BASE}/bad_id")

        assert response.status_code == 404
        assert response.json()["detail"] == "Restaurant not found"


# ══════════════════════════════════════════════════════════════════
# PROTECTED ROUTES — use owner_client (dependency_overrides handles auth)
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_my_restaurant_success(owner_client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_all_restaurants", new_callable=AsyncMock) as mock_all:
        mock_all.return_value = [fake_restaurant()]

        response = await owner_client.get(f"{BASE}/mine")

        assert response.status_code == 200
        assert response.json()["owner_id"] == "owner_001"


@pytest.mark.asyncio
async def test_get_my_restaurant_not_found(owner_client: AsyncClient):
    with patch("app.routes.restaurant_routes.get_all_restaurants", new_callable=AsyncMock) as mock_all:
        mock_all.return_value = [{"id": "rest_999", "owner_id": "someone_else"}]

        response = await owner_client.get(f"{BASE}/mine")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_restaurant_success(owner_client: AsyncClient):
    with patch("app.routes.restaurant_routes.create_restaurant", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = fake_restaurant()

        response = await owner_client.post(f"{BASE}/", json=create_payload())

        assert response.status_code == 200
        assert response.json()["name"] == "Spice Garden"


@pytest.mark.asyncio
async def test_create_restaurant_missing_field(owner_client: AsyncClient):
    incomplete = create_payload()
    del incomplete["name"]

    response = await owner_client.post(f"{BASE}/", json=incomplete)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_restaurant_no_auth(client: AsyncClient):
    """Without token, should get 401"""
    response = await client.post(f"{BASE}/", json=create_payload())
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_restaurant_success(owner_client: AsyncClient):
    with patch("app.routes.restaurant_routes.update_restaurant", new_callable=AsyncMock) as mock_update:
        mock_update.return_value = {**fake_restaurant(), "name": "New Name"}

        response = await owner_client.put(f"{BASE}/rest_123", json={"name": "New Name"})

        assert response.status_code == 200
        assert response.json()["name"] == "New Name"


@pytest.mark.asyncio
async def test_update_restaurant_wrong_owner(owner_client: AsyncClient):
    with patch("app.routes.restaurant_routes.update_restaurant", new_callable=AsyncMock) as mock_update:
        mock_update.side_effect = HTTPException(
            status_code=403,
            detail="Not your restaurant"
        )

        response = await owner_client.put(f"{BASE}/rest_123", json={"name": "Hack Name"})

        assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_restaurant_not_found(owner_client: AsyncClient):
    with patch("app.routes.restaurant_routes.update_restaurant", new_callable=AsyncMock) as mock_update:
        mock_update.side_effect = HTTPException(status_code=404, detail="Restaurant not found")

        response = await owner_client.put(f"{BASE}/bad_id", json={"name": "X"})

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_restaurant_no_auth(client: AsyncClient):
    """Without token, should get 401"""
    response = await client.put(f"{BASE}/rest_123", json={"name": "X"})
    assert response.status_code == 401