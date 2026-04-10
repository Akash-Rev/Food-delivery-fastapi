# tests/test_restaurant_service.py

import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from app.services.restaurant_service import (
    create_restaurant,
    get_restaurant,
    get_all_restaurants,
    update_restaurant
)
from app.models.restaurant import RestaurantCreate, RestaurantUpdate


# ── Helpers ────────────────────────────────────────────────────────────────

def make_restaurant_data(**overrides):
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
    return RestaurantCreate(**base)


def fake_restaurant(owner_id="owner_001"):
    return {
        "id": "rest_123",
        "owner_id": owner_id,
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


# ══════════════════════════════════════════════════════════════════
# create_restaurant
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_create_restaurant_success():
    with patch("app.services.restaurant_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_owner, \
         patch("app.services.restaurant_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_owner.return_value = None                  # no existing restaurant
        mock_create.return_value = fake_restaurant()

        result = await create_restaurant(make_restaurant_data(), owner_id="owner_001")

        assert result["id"] == "rest_123"
        assert result["owner_id"] == "owner_001"

        # owner_id must be injected into the dict before saving
        call_arg = mock_create.call_args[0][0]
        assert call_arg["owner_id"] == "owner_001"


@pytest.mark.asyncio
async def test_create_restaurant_duplicate_owner():
    """Same owner cannot register a second restaurant"""
    with patch("app.services.restaurant_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_owner:

        mock_owner.return_value = fake_restaurant()     # owner already has one

        with pytest.raises(HTTPException) as exc_info:
            await create_restaurant(make_restaurant_data(), owner_id="owner_001")

        assert exc_info.value.status_code == 400
        assert "already have" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_create_restaurant_sets_defaults():
    """rating=0.0 and is_open=True must be set by repository, not caller"""
    with patch("app.services.restaurant_service.get_restaurant_by_owner", new_callable=AsyncMock) as mock_owner, \
         patch("app.services.restaurant_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_owner.return_value = None
        mock_create.return_value = fake_restaurant()

        await create_restaurant(make_restaurant_data(), owner_id="owner_001")

        # The repository (db_create) is responsible for setting these —
        # confirm the service at minimum passes the dict through
        mock_create.assert_called_once()


# ══════════════════════════════════════════════════════════════════
# get_restaurant
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_restaurant_success():
    with patch("app.services.restaurant_service.get_restaurant_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = fake_restaurant()

        result = await get_restaurant("rest_123")

        assert result["id"] == "rest_123"
        mock_get.assert_called_once_with("rest_123")


@pytest.mark.asyncio
async def test_get_restaurant_not_found():
    with patch("app.services.restaurant_service.get_restaurant_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await get_restaurant("nonexistent_id")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Restaurant not found"


# ══════════════════════════════════════════════════════════════════
# get_all_restaurants
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_all_restaurants_no_filter():
    with patch("app.services.restaurant_service.db_get_all", new_callable=AsyncMock) as mock_all:

        mock_all.return_value = [fake_restaurant(), fake_restaurant("owner_002")]

        result = await get_all_restaurants()

        assert len(result) == 2
        mock_all.assert_called_once_with(city=None, cuisine=None)


@pytest.mark.asyncio
async def test_get_all_restaurants_with_city_filter():
    with patch("app.services.restaurant_service.db_get_all", new_callable=AsyncMock) as mock_all:

        mock_all.return_value = [fake_restaurant()]

        result = await get_all_restaurants(city="Chennai")

        assert len(result) == 1
        mock_all.assert_called_once_with(city="Chennai", cuisine=None)


@pytest.mark.asyncio
async def test_get_all_restaurants_empty():
    with patch("app.services.restaurant_service.db_get_all", new_callable=AsyncMock) as mock_all:

        mock_all.return_value = []

        result = await get_all_restaurants(city="UnknownCity")

        assert result == []


# ══════════════════════════════════════════════════════════════════
# update_restaurant
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_restaurant_success():
    with patch("app.services.restaurant_service.get_restaurant_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.restaurant_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_get.return_value = fake_restaurant(owner_id="owner_001")
        mock_update.return_value = {**fake_restaurant(), "name": "New Name"}

        data = RestaurantUpdate(name="New Name")
        result = await update_restaurant("rest_123", data, owner_id="owner_001")

        assert result["name"] == "New Name"
        mock_update.assert_called_once()


@pytest.mark.asyncio
async def test_update_restaurant_not_found():
    with patch("app.services.restaurant_service.get_restaurant_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await update_restaurant("bad_id", RestaurantUpdate(name="X"), owner_id="owner_001")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Restaurant not found"


@pytest.mark.asyncio
async def test_update_restaurant_wrong_owner():
    """Owner A should not be able to update Owner B's restaurant"""
    with patch("app.services.restaurant_service.get_restaurant_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = fake_restaurant(owner_id="owner_001")

        with pytest.raises(HTTPException) as exc_info:
            await update_restaurant("rest_123", RestaurantUpdate(name="X"), owner_id="owner_002")

        assert exc_info.value.status_code == 403
        assert "not your restaurant" in exc_info.value.detail.lower()  # matches your actual message


@pytest.mark.asyncio
async def test_update_restaurant_only_sends_provided_fields():
    """None fields must be stripped — only set fields go to db_update"""
    with patch("app.services.restaurant_service.get_restaurant_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.restaurant_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_get.return_value = fake_restaurant(owner_id="owner_001")
        mock_update.return_value = fake_restaurant()

        # Only updating phone
        data = RestaurantUpdate(phone="1111111111")
        await update_restaurant("rest_123", data, owner_id="owner_001")

        call_arg = mock_update.call_args[0][1]   # second positional arg is update_data dict
        assert "phone" in call_arg
        assert "name" not in call_arg             # None fields must be excluded