# tests/test_order_routes.py

import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from fastapi import HTTPException
from app.dependencies.auth import get_current_user
from app.enums import UserRole

BASE = "/api/orders"


def fake_order(**overrides):
    base = {
        "id": "order_001",
        "customer_id": "cust_001",
        "restaurant_id": "rest_123",
        "delivery_partner_id": None,
        "items": [{"menu_id": "menu_001", "item_name": "Butter Chicken", "quantity": 2, "price": 250.0}],
        "total_amount": 500.0,
        "payment_status": "paid",
        "order_status": "placed",
        "special_instructions": None
    }
    base.update(overrides)
    return base

def order_payload(**overrides):
    base = {
        "restaurant_id": "rest_123",
        "items": [
            {"menu_id": "menu_001", "item_name": "Butter Chicken", "quantity": 2, "price": 250.0}
        ],
        "special_instructions": None
    }
    base.update(overrides)
    return base

def fake_customer():
    return {"id": "cust_001", "email": "cust@example.com", "role": "customer"}

def fake_owner():
    return {"id": "owner_001", "email": "owner@example.com", "role": "restaurant_owner"}


# ── Customer client fixture (inline — uses app from conftest) ──────────────
# We use pytest fixtures defined in conftest.py for owner_client.
# For customer routes, define a customer_client fixture here directly.

from main import app
from httpx import ASGITransport

@pytest.fixture
async def customer_client():
    app.dependency_overrides[get_current_user] = fake_customer

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════
# POST /orders/  — customer places order
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_place_order_success(customer_client: AsyncClient):
    with patch("app.routes.order_routes.place_order", new_callable=AsyncMock) as mock_place:
        mock_place.return_value = fake_order()

        response = await customer_client.post(f"{BASE}/", json=order_payload())

        assert response.status_code == 200
        assert response.json()["id"] == "order_001"
        assert response.json()["total_amount"] == 500.0


@pytest.mark.asyncio
async def test_place_order_menu_item_not_found(customer_client: AsyncClient):
    with patch("app.routes.order_routes.place_order", new_callable=AsyncMock) as mock_place:
        mock_place.side_effect = HTTPException(status_code=404, detail="Menu item menu_001 not found")

        response = await customer_client.post(f"{BASE}/", json=order_payload())

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_place_order_item_not_available(customer_client: AsyncClient):
    with patch("app.routes.order_routes.place_order", new_callable=AsyncMock) as mock_place:
        mock_place.side_effect = HTTPException(status_code=400, detail="Butter Chicken is not available")

        response = await customer_client.post(f"{BASE}/", json=order_payload())

        assert response.status_code == 400
        assert "not available" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_place_order_missing_field(customer_client: AsyncClient):
    incomplete = order_payload()
    del incomplete["restaurant_id"]   # required field

    response = await customer_client.post(f"{BASE}/", json=incomplete)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_place_order_no_auth(client: AsyncClient):
    response = await client.post(f"{BASE}/", json=order_payload())
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# GET /orders/my-orders  — customer views their orders
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_my_orders_success(customer_client: AsyncClient):
    with patch("app.routes.order_routes.get_customer_orders", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = [fake_order(), fake_order()]

        response = await customer_client.get(f"{BASE}/my-orders")

        assert response.status_code == 200
        assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_my_orders_empty(customer_client: AsyncClient):
    with patch("app.routes.order_routes.get_customer_orders", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = []

        response = await customer_client.get(f"{BASE}/my-orders")

        assert response.status_code == 200
        assert response.json() == []


@pytest.mark.asyncio
async def test_my_orders_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/my-orders")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# GET /orders/restaurant-orders/{restaurant_id}  — owner views orders
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_restaurant_orders_success(owner_client: AsyncClient):
    with patch("app.routes.order_routes.get_restaurant_orders", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = [fake_order(), fake_order(), fake_order()]

        response = await owner_client.get(f"{BASE}/restaurant-orders/rest_123")

        assert response.status_code == 200
        assert len(response.json()) == 3


@pytest.mark.asyncio
async def test_restaurant_orders_empty(owner_client: AsyncClient):
    with patch("app.routes.order_routes.get_restaurant_orders", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = []

        response = await owner_client.get(f"{BASE}/restaurant-orders/rest_123")

        assert response.status_code == 200
        assert response.json() == []


@pytest.mark.asyncio
async def test_restaurant_orders_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/restaurant-orders/rest_123")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# GET /orders/{order_id}  — any logged-in user
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_single_order_success(customer_client: AsyncClient):
    with patch("app.routes.order_routes.get_order", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = fake_order()

        response = await customer_client.get(f"{BASE}/order_001")

        assert response.status_code == 200
        assert response.json()["id"] == "order_001"


@pytest.mark.asyncio
async def test_get_single_order_not_found(customer_client: AsyncClient):
    with patch("app.routes.order_routes.get_order", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = HTTPException(status_code=404, detail="Order not found")

        response = await customer_client.get(f"{BASE}/bad_id")

        assert response.status_code == 404
        assert response.json()["detail"] == "Order not found"


@pytest.mark.asyncio
async def test_get_single_order_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/order_001")
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# PATCH /orders/{order_id}/status  — restaurant owner updates status
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_order_status_success(owner_client: AsyncClient):
    with patch("app.routes.order_routes.update_order_status", new_callable=AsyncMock) as mock_update:
        mock_update.return_value = fake_order(order_status="confirmed")

        response = await owner_client.patch(
            f"{BASE}/order_001/status",
            json={"order_status": "confirmed"}
        )

        assert response.status_code == 200
        assert response.json()["order_status"] == "confirmed"


@pytest.mark.asyncio
async def test_update_order_status_not_found(owner_client: AsyncClient):
    with patch("app.routes.order_routes.update_order_status", new_callable=AsyncMock) as mock_update:
        mock_update.side_effect = HTTPException(status_code=404, detail="Order not found")

        response = await owner_client.patch(
            f"{BASE}/bad_id/status",
            json={"order_status": "confirmed"}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_order_status_invalid_value(owner_client: AsyncClient):
    """Sending a status value not in OrderStatus enum → 422"""
    response = await owner_client.patch(
        f"{BASE}/order_001/status",
        json={"order_status": "flying"}   # not a valid enum value
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_order_status_no_auth(client: AsyncClient):
    response = await client.patch(
        f"{BASE}/order_001/status",
        json={"order_status": "confirmed"}
    )
    assert response.status_code == 401