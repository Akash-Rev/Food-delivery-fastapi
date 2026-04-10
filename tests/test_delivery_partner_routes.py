import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException
from app.dependencies.auth import get_current_user
from main import app

BASE = "/api/partners"


# ── Auth fixtures ──────────────────────────────────────────────────

def fake_partner_user():
    return {"id": "user_001", "email": "partner@example.com", "role": "delivery_partner"}


@pytest.fixture
async def partner_client():
    app.dependency_overrides[get_current_user] = fake_partner_user

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Fake data ──────────────────────────────────────────────────────

def fake_partner(**overrides):
    base = {
        "id": "partner_doc_001",
        "user_id": "user_001",
        "vehicle_type": "bike",
        "is_available": False,
        "current_latitude": None,
        "current_longitude": None,
        "rating": 0.0,
        "total_earnings": 0.0,
        "license_url": None,
    }
    base.update(overrides)
    return base


# ══════════════════════════════════════════════════════════════════
# POST /partners/profile  — create delivery partner profile
# ══════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_create_profile_invalid_vehicle_type(partner_client: AsyncClient):
    """Invalid VehicleType enum → 422 Unprocessable Entity."""
    response = await partner_client.post(
        f"{BASE}/profile",
        json={"vehicle_type": "helicopter"}   # not a valid VehicleType
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_profile_missing_vehicle_type(partner_client: AsyncClient):
    """Missing required field → 422."""
    response = await partner_client.post(f"{BASE}/profile", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_profile_no_auth(client: AsyncClient):
    response = await client.post(f"{BASE}/profile", json={"vehicle_type": "bike"})
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# PATCH /partners/availability  — toggle availability
# ══════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_set_availability_true(partner_client: AsyncClient):
    with patch("app.routes.delivery_partner_routes.toggle_availability", new_callable=AsyncMock) as mock_toggle:
        mock_toggle.return_value = {"message": "Availability set to True"}

        response = await partner_client.patch(
            f"{BASE}/availability",
            params={"is_available": True}
        )

        assert response.status_code == 200
        assert response.json()["message"] == "Availability set to True"


@pytest.mark.asyncio
async def test_set_availability_false(partner_client: AsyncClient):
    with patch("app.routes.delivery_partner_routes.toggle_availability", new_callable=AsyncMock) as mock_toggle:
        mock_toggle.return_value = {"message": "Availability set to False"}

        response = await partner_client.patch(
            f"{BASE}/availability",
            params={"is_available": False}
        )

        assert response.status_code == 200
        assert response.json()["message"] == "Availability set to False"


@pytest.mark.asyncio
async def test_set_availability_partner_not_found(partner_client: AsyncClient):
    with patch("app.routes.delivery_partner_routes.toggle_availability", new_callable=AsyncMock) as mock_toggle:
        mock_toggle.side_effect = HTTPException(status_code=404, detail="Partner not found")

        response = await partner_client.patch(
            f"{BASE}/availability",
            params={"is_available": True}
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_set_availability_no_auth(client: AsyncClient):
    response = await client.patch(f"{BASE}/availability", params={"is_available": True})
    assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════
# GET /partners/profile  — get own profile
# ══════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_get_profile_no_auth(client: AsyncClient):
    response = await client.get(f"{BASE}/profile")
    assert response.status_code == 401