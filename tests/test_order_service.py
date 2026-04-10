# tests/test_order_service.py

import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from app.services.order_service import (
    place_order,
    get_order,
    get_customer_orders,
    get_restaurant_orders,
    update_order_status
)
from app.models.order import OrderCreate, OrderItem
from app.enums import OrderStatus


# ── Helpers ────────────────────────────────────────────────────────────────

def make_order_item(menu_id="menu_001", quantity=2, price=250.0):
    return OrderItem(
        menu_id=menu_id,
        item_name="Butter Chicken",
        quantity=quantity,
        price=price
    )

def make_order_data(**overrides):
    base = {
        "restaurant_id": "rest_123",
        "items": [make_order_item()],
        "special_instructions": None,
        "coupon_code": None
    }
    base.update(overrides)
    return OrderCreate(**base)

def fake_menu_item(is_available=True):
    return {
        "id": "menu_001",
        "item_name": "Butter Chicken",
        "price": 250.0,
        "is_available": is_available
    }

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


# ══════════════════════════════════════════════════════════════════
# place_order
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_place_order_success():
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu, \
         patch("app.services.order_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_menu.return_value = fake_menu_item()
        mock_create.return_value = fake_order()

        result = await place_order(make_order_data(), customer_id="cust_001")

        assert result["id"] == "order_001"
        assert result["customer_id"] == "cust_001"
        assert result["total_amount"] == 500.0


@pytest.mark.asyncio
async def test_place_order_calculates_total_correctly():
    """2 items × price should equal total_amount passed to db_create"""
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu, \
         patch("app.services.order_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_menu.return_value = fake_menu_item()   # price = 250.0
        mock_create.return_value = fake_order()

        await place_order(make_order_data(items=[make_order_item(quantity=2)]), customer_id="cust_001")

        call_arg = mock_create.call_args[0][0]
        assert call_arg["total_amount"] == 500.0    # 250 × 2


@pytest.mark.asyncio
async def test_place_order_multiple_items_total():
    """Multiple different items — total must sum all correctly"""
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu, \
         patch("app.services.order_service.db_create", new_callable=AsyncMock) as mock_create:

        # First call returns item at 250, second call returns item at 100
        mock_menu.side_effect = [
            {"id": "menu_001", "item_name": "Butter Chicken", "price": 250.0, "is_available": True},
            {"id": "menu_002", "item_name": "Naan",           "price": 50.0,  "is_available": True},
        ]
        mock_create.return_value = fake_order(total_amount=350.0)

        items = [
            make_order_item(menu_id="menu_001", quantity=1, price=250.0),
            make_order_item(menu_id="menu_002", quantity=2, price=50.0),
        ]
        await place_order(make_order_data(items=items), customer_id="cust_001")

        call_arg = mock_create.call_args[0][0]
        assert call_arg["total_amount"] == 350.0    # 250×1 + 50×2


@pytest.mark.asyncio
async def test_place_order_menu_item_not_found():
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu:

        mock_menu.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await place_order(make_order_data(), customer_id="cust_001")

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_place_order_item_not_available():
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu:

        mock_menu.return_value = fake_menu_item(is_available=False)

        with pytest.raises(HTTPException) as exc_info:
            await place_order(make_order_data(), customer_id="cust_001")

        assert exc_info.value.status_code == 400
        assert "not available" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_place_order_sets_correct_defaults():
    """order_status=placed, payment_status=paid, delivery_partner_id=None"""
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu, \
         patch("app.services.order_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_menu.return_value = fake_menu_item()
        mock_create.return_value = fake_order()

        await place_order(make_order_data(), customer_id="cust_001")

        call_arg = mock_create.call_args[0][0]
        assert call_arg["order_status"].value   == "placed"
        assert call_arg["payment_status"].value == "paid"
        assert call_arg["delivery_partner_id"]  is None


@pytest.mark.asyncio
async def test_place_order_customer_id_is_injected():
    with patch("app.services.order_service.get_menu_item_by_id", new_callable=AsyncMock) as mock_menu, \
         patch("app.services.order_service.db_create", new_callable=AsyncMock) as mock_create:

        mock_menu.return_value = fake_menu_item()
        mock_create.return_value = fake_order()

        await place_order(make_order_data(), customer_id="cust_999")

        call_arg = mock_create.call_args[0][0]
        assert call_arg["customer_id"] == "cust_999"


# ══════════════════════════════════════════════════════════════════
# get_order
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_order_success():
    with patch("app.services.order_service.get_order_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = fake_order()

        result = await get_order("order_001")

        assert result["id"] == "order_001"
        mock_get.assert_called_once_with("order_001")


@pytest.mark.asyncio
async def test_get_order_not_found():
    with patch("app.services.order_service.get_order_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await get_order("bad_id")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Order not found"


# ══════════════════════════════════════════════════════════════════
# get_customer_orders
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_customer_orders_returns_list():
    with patch("app.services.order_service.get_orders_by_customer", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = [fake_order(), fake_order()]

        result = await get_customer_orders("cust_001")

        assert len(result) == 2
        mock_get.assert_called_once_with("cust_001")


@pytest.mark.asyncio
async def test_get_customer_orders_empty():
    with patch("app.services.order_service.get_orders_by_customer", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = []

        result = await get_customer_orders("cust_001")

        assert result == []


# ══════════════════════════════════════════════════════════════════
# get_restaurant_orders
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_restaurant_orders_returns_list():
    with patch("app.services.order_service.get_orders_by_restaurant", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = [fake_order(), fake_order(), fake_order()]

        result = await get_restaurant_orders("rest_123")

        assert len(result) == 3
        mock_get.assert_called_once_with("rest_123")


@pytest.mark.asyncio
async def test_get_restaurant_orders_empty():
    with patch("app.services.order_service.get_orders_by_restaurant", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = []

        result = await get_restaurant_orders("rest_123")

        assert result == []


# ══════════════════════════════════════════════════════════════════
# update_order_status
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_update_order_status_success():
    with patch("app.services.order_service.get_order_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.order_service.db_update_status", new_callable=AsyncMock) as mock_update:

        mock_get.return_value = fake_order()
        mock_update.return_value = fake_order(order_status="confirmed")

        result = await update_order_status("order_001", OrderStatus.confirmed, "owner_001")

        assert result["order_status"] == "confirmed"
        mock_update.assert_called_once_with("order_001", "confirmed")


@pytest.mark.asyncio
async def test_update_order_status_not_found():
    with patch("app.services.order_service.get_order_by_id", new_callable=AsyncMock) as mock_get:

        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await update_order_status("bad_id", OrderStatus.confirmed, "owner_001")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Order not found"


@pytest.mark.asyncio
async def test_update_order_status_passes_value_not_enum():
    """db_update_status must receive the string value, not the enum object"""
    with patch("app.services.order_service.get_order_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.order_service.db_update_status", new_callable=AsyncMock) as mock_update:

        mock_get.return_value = fake_order()
        mock_update.return_value = fake_order(order_status="preparing")

        await update_order_status("order_001", OrderStatus.preparing, "owner_001")

        # Must pass "preparing" string, not OrderStatus.preparing enum
        mock_update.assert_called_once_with("order_001", "preparing")