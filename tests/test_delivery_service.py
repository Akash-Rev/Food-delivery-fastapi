# tests/test_delivery_service.py

import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from app.services.delivery_service import (
    get_delivery_status,
    accept_order,
    update_delivery
)
from app.models.delivery import DeliveryUpdate
from app.enums import DeliveryStatus


# ── Helpers ────────────────────────────────────────────────────────────────

def fake_delivery(**overrides):
    base = {
        "id": "del_001",
        "order_id": "order_001",
        "partner_id": "partner_001",
        "status": "assigned",
        "pickup_time": None,
        "delivered_time": None
    }
    base.update(overrides)
    return base

def fake_order(**overrides):
    base = {
        "id": "order_001",
        "order_status": "ready",
        "delivery_partner_id": None,
        "restaurant_id": "rest_123",
        "customer_id": "cust_001"
    }
    base.update(overrides)
    return base


# ══════════════════════════════════════════════════════════════════
# get_delivery_status
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_delivery_status_success():
    with patch("app.services.delivery_service.get_delivery_by_order", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = fake_delivery()

        result = await get_delivery_status("order_001")

        assert result["id"] == "del_001"
        assert result["status"] == "assigned"
        mock_get.assert_called_once_with("order_001")


@pytest.mark.asyncio
async def test_get_delivery_status_not_found():
    with patch("app.services.delivery_service.get_delivery_by_order", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await get_delivery_status("bad_id")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Delivery not found"


# ══════════════════════════════════════════════════════════════════
# accept_order
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_accept_order_success():
    with patch("app.services.delivery_service.get_order_by_id", new_callable=AsyncMock) as mock_order, \
         patch("app.services.delivery_service.assign_delivery_partner", new_callable=AsyncMock) as mock_assign, \
         patch("app.services.delivery_service.create_delivery", new_callable=AsyncMock) as mock_create:

        mock_order.return_value = fake_order()
        mock_assign.return_value = None
        mock_create.return_value = fake_delivery()

        result = await accept_order("order_001", "partner_001")

        assert result["id"] == "del_001"
        assert result["partner_id"] == "partner_001"

        mock_assign.assert_called_once_with("order_001", "partner_001")
        mock_create.assert_called_once_with("order_001", "partner_001")


@pytest.mark.asyncio
async def test_accept_order_not_found():
    with patch("app.services.delivery_service.get_order_by_id", new_callable=AsyncMock) as mock_order:

        mock_order.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await accept_order("bad_id", "partner_001")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Order not found"


@pytest.mark.asyncio
async def test_accept_order_not_ready():
    """Order must be in 'ready' status to be accepted"""
    with patch("app.services.delivery_service.get_order_by_id", new_callable=AsyncMock) as mock_order:

        mock_order.return_value = fake_order(order_status="preparing")  # not ready

        with pytest.raises(HTTPException) as exc_info:
            await accept_order("order_001", "partner_001")

        assert exc_info.value.status_code == 400
        assert "not ready" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_accept_order_already_taken():
    """Order already assigned to another partner"""
    with patch("app.services.delivery_service.get_order_by_id", new_callable=AsyncMock) as mock_order:

        mock_order.return_value = fake_order(delivery_partner_id="other_partner")

        with pytest.raises(HTTPException) as exc_info:
            await accept_order("order_001", "partner_001")

        assert exc_info.value.status_code == 400
        assert "already taken" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_accept_order_creates_delivery_record():
    """Delivery record must be created with correct order_id and partner_id"""
    with patch("app.services.delivery_service.get_order_by_id", new_callable=AsyncMock) as mock_order, \
         patch("app.services.delivery_service.assign_delivery_partner", new_callable=AsyncMock), \
         patch("app.services.delivery_service.create_delivery", new_callable=AsyncMock) as mock_create:

        mock_order.return_value = fake_order()
        mock_create.return_value = fake_delivery()

        await accept_order("order_001", "partner_999")

        mock_create.assert_called_once_with("order_001", "partner_999")


# ══════════════════════════════════════════════════════════════════
# update_delivery
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_delivery_success():
    with patch("app.services.delivery_service.get_delivery_by_order", new_callable=AsyncMock) as mock_get, \
         patch("app.services.delivery_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_get.return_value = fake_delivery()
        mock_update.return_value = fake_delivery(status="picked_up")

        data = DeliveryUpdate(status=DeliveryStatus.picked_up)
        result = await update_delivery("order_001", data)

        assert result["status"] == "picked_up"
        mock_update.assert_called_once_with("order_001", "picked_up")


@pytest.mark.asyncio
async def test_update_delivery_not_found():
    with patch("app.services.delivery_service.get_delivery_by_order", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = None

        data = DeliveryUpdate(status=DeliveryStatus.picked_up)

        with pytest.raises(HTTPException) as exc_info:
            await update_delivery("bad_id", data)

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Delivery not found"


@pytest.mark.asyncio
async def test_update_delivery_passes_string_value_to_db():
    """db_update must receive string value, not the enum object"""
    with patch("app.services.delivery_service.get_delivery_by_order", new_callable=AsyncMock) as mock_get, \
         patch("app.services.delivery_service.db_update", new_callable=AsyncMock) as mock_update:

        mock_get.return_value = fake_delivery()
        mock_update.return_value = fake_delivery(status="delivered")

        data = DeliveryUpdate(status=DeliveryStatus.delivered)
        await update_delivery("order_001", data)

        mock_update.assert_called_once_with("order_001", "delivered")