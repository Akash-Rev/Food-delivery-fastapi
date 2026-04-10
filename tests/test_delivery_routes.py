# tests/test_delivery_routes.py

import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException
from app.dependencies.auth import get_current_user
from main import app

BASE = "/api/delivery"


# ── Delivery partner client fixture ───────────────────────────────────────

def fake_partner():
    return {"id": "partner_001", "email": "partner@example.com", "role": "delivery_partner"}

def fake_customer():
    return {"id": "cust_001", "email": "cust@example.com", "role": "customer"}

@pytest.fixture
async def partner_client():
    app.dependency_overrides[get_current_user] = fake_partner

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()

@pytest.fixture
async def customer_client():
    app.dependency_overrides[get_current_user] = fake_customer

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Fake data ──────────────────────────────────────────────────────────────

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

def fake_order():
    return {
        "id": "order_001",
        "order_status": "ready",
        "delivery_partner_id": None,
        "restaurant_id": "rest_123"
    }


# ══════════════════════════════════════════════════════════════════
# GET /delivery/available-orders  — delivery partner only
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_available_orders_success(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.get_ready_orders", new_callable=AsyncMock) as mock_ready:
        mock_ready.return_value = [fake_order(), fake_order()]

        response = await partner_client.get(f"{BASE}/available-orders")

        assert response.status_code == 200
        assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_get_available_orders_empty(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.get_ready_orders", new_callable=AsyncMock) as mock_ready:
        mock_ready.return_value = []

        response = await partner_client.get(f"{BASE}/available-orders")

        assert response.status_code == 200
        assert response.json() == []


@pytest.mark.asyncio
async def test_get_available_orders_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/available-orders")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# POST /delivery/accept/{order_id}  — delivery partner only
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_accept_delivery_success(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.accept_order", new_callable=AsyncMock) as mock_accept:
        mock_accept.return_value = fake_delivery()

        response = await partner_client.post(f"{BASE}/accept/order_001")

        assert response.status_code == 200
        assert response.json()["partner_id"] == "partner_001"


@pytest.mark.asyncio
async def test_accept_delivery_order_not_ready(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.accept_order", new_callable=AsyncMock) as mock_accept:
        mock_accept.side_effect = HTTPException(
            status_code=400,
            detail="Order is not ready for pickup yet"
        )

        response = await partner_client.post(f"{BASE}/accept/order_001")

        assert response.status_code == 400
        assert "not ready" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_accept_delivery_already_taken(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.accept_order", new_callable=AsyncMock) as mock_accept:
        mock_accept.side_effect = HTTPException(
            status_code=400,
            detail="Order already taken by another partner"
        )

        response = await partner_client.post(f"{BASE}/accept/order_001")

        assert response.status_code == 400
        assert "already taken" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_accept_delivery_order_not_found(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.accept_order", new_callable=AsyncMock) as mock_accept:
        mock_accept.side_effect = HTTPException(status_code=404, detail="Order not found")

        response = await partner_client.post(f"{BASE}/accept/bad_id")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_accept_delivery_no_auth(client: AsyncClient):
    response = await client.post(f"{BASE}/accept/order_001")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# GET /delivery/active  — delivery partner only
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_active_delivery_success(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.get_active_delivery_by_partner", new_callable=AsyncMock) as mock_active:
        mock_active.return_value = fake_delivery()

        response = await partner_client.get(f"{BASE}/active")

        assert response.status_code == 200
        assert response.json()["status"] == "assigned"


@pytest.mark.asyncio
async def test_get_active_delivery_none(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.get_active_delivery_by_partner", new_callable=AsyncMock) as mock_active:
        mock_active.return_value = None

        response = await partner_client.get(f"{BASE}/active")

        assert response.status_code == 404
        assert response.json()["detail"] == "No active delivery"


@pytest.mark.asyncio
async def test_get_active_delivery_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/active")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# GET /delivery/{order_id}  — any logged-in user (track)
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_track_delivery_success(customer_client: AsyncClient):
    with patch("app.routes.delivery_routes.get_delivery_status", new_callable=AsyncMock) as mock_status:
        mock_status.return_value = fake_delivery()

        response = await customer_client.get(f"{BASE}/order_001")

        assert response.status_code == 200
        assert response.json()["order_id"] == "order_001"


@pytest.mark.asyncio
async def test_track_delivery_not_found(customer_client: AsyncClient):
    with patch("app.routes.delivery_routes.get_delivery_status", new_callable=AsyncMock) as mock_status:
        mock_status.side_effect = HTTPException(status_code=404, detail="Delivery not found")

        response = await customer_client.get(f"{BASE}/bad_id")

        assert response.status_code == 404
        assert response.json()["detail"] == "Delivery not found"


@pytest.mark.asyncio
async def test_track_delivery_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/order_001")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# PATCH /delivery/{order_id}  — delivery partner only
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_delivery_status_success(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.update_delivery", new_callable=AsyncMock) as mock_update:
        mock_update.return_value = fake_delivery(status="picked_up")

        response = await partner_client.patch(
            f"{BASE}/order_001",
            json={"status": "picked_up"}
        )

        assert response.status_code == 200
        assert response.json()["status"] == "picked_up"


@pytest.mark.asyncio
async def test_update_delivery_status_not_found(partner_client: AsyncClient):
    with patch("app.routes.delivery_routes.update_delivery", new_callable=AsyncMock) as mock_update:
        mock_update.side_effect = HTTPException(status_code=404, detail="Delivery not found")

        response = await partner_client.patch(
            f"{BASE}/bad_id",
            json={"status": "picked_up"}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_delivery_status_invalid_value(partner_client: AsyncClient):
    """Invalid DeliveryStatus enum value → 422"""
    response = await partner_client.patch(
        f"{BASE}/order_001",
        json={"status": "flying"}   # not a valid DeliveryStatus
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_delivery_status_no_auth(client: AsyncClient):
    response = await client.patch(
        f"{BASE}/order_001",
        json={"status": "picked_up"}
    )
    assert response.status_code == 401