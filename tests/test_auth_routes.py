# tests/test_auth_routes.py

import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from fastapi import HTTPException


BASE = "/api/auth"

def register_payload(email="user@example.com", role="customer"):
    return {
        "name": "Test User",
        "email": email,
        "phone": "9876543210",
        "password": "secret123",
        "role": role
    }


# ── Test 1: Successful registration returns 200 ────────────────────────────

@pytest.mark.asyncio
async def test_register_route_success(client: AsyncClient):
    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate, \
         patch("app.routes.auth_routes.register_user", new_callable=AsyncMock) as mock_service:

        # Redis says: not rate limited
        mock_rate.return_value = False

        # Service says: registration successful
        mock_service.return_value = {
            "message": "Registration successful",
            "user_id": "abc123"
        }

        response = await client.post(f"{BASE}/register", json=register_payload())

        assert response.status_code == 200
        assert response.json()["message"] == "Registration successful"
        assert response.json()["user_id"] == "abc123"


# ── Test 2: Rate limited → should return 429 ──────────────────────────────

@pytest.mark.asyncio
async def test_register_route_rate_limited(client: AsyncClient):
    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate:

        # Redis says: this IP is rate limited
        mock_rate.return_value = True

        response = await client.post(f"{BASE}/register", json=register_payload())

        assert response.status_code == 429
        assert "Too many requests" in response.json()["detail"]


# ── Test 3: Email already registered → returns 400 ────────────────────────

@pytest.mark.asyncio
async def test_register_route_email_already_exists(client: AsyncClient):
    from fastapi import HTTPException, status

    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate, \
         patch("app.routes.auth_routes.register_user", new_callable=AsyncMock) as mock_service:

        mock_rate.return_value = False

        # Service raises: email already exists
        mock_service.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

        response = await client.post(f"{BASE}/register", json=register_payload())

        assert response.status_code == 400
        assert response.json()["detail"] == "Email already registered"


# ── Test 4: Missing required field → returns 422 (Pydantic validation) ────

@pytest.mark.asyncio
async def test_register_route_missing_field(client: AsyncClient):

    # Sending payload without 'email' — Pydantic should reject it
    incomplete_payload = {
        "name": "Test User",
        "phone": "9876543210",
        "password": "secret123",
        "role": "customer"
        # email is missing
    }

    response = await client.post(f"{BASE}/register", json=incomplete_payload)

    assert response.status_code == 422   # Unprocessable Entity


# ── Test 5: Delivery partner registration ─────────────────────────────────

@pytest.mark.asyncio
async def test_register_route_delivery_partner(client: AsyncClient):
    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate, \
         patch("app.routes.auth_routes.register_user", new_callable=AsyncMock) as mock_service:

        mock_rate.return_value = False
        mock_service.return_value = {
            "message": "Registration successful",
            "user_id": "driver_999"
        }

        response = await client.post(
            f"{BASE}/register",
            json=register_payload(email="driver@example.com", role="delivery_partner")
        )

        assert response.status_code == 200
        assert response.json()["user_id"] == "driver_999"
    
# ─────────────────────────────────────────────
# LOGIN ROUTE TESTS
# ─────────────────────────────────────────────

def login_payload(email="test@example.com", password="secret123"):
    return {"email": email, "password": password}


# ── Test 1: Successful login returns token ─────────────────────────────────

@pytest.mark.asyncio
async def test_login_route_success(client: AsyncClient):
    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate, \
         patch("app.routes.auth_routes.login_user", new_callable=AsyncMock) as mock_service:

        mock_rate.return_value = False
        mock_service.return_value = {
            "access_token": "fake_jwt_token",
            "token_type": "bearer",
            "role": "customer",
            "user_id": "user_123"
        }

        response = await client.post(f"{BASE}/login", json=login_payload())

        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "fake_jwt_token"
        assert data["token_type"] == "bearer"
        assert data["role"] == "customer"


# ── Test 2: Rate limited → 429 ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_route_rate_limited(client: AsyncClient):
    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate:

        mock_rate.return_value = True

        response = await client.post(f"{BASE}/login", json=login_payload())

        assert response.status_code == 429
        assert "Too many login attempts" in response.json()["detail"]


# ── Test 3: Wrong credentials → 401 ───────────────────────────────────────

@pytest.mark.asyncio
async def test_login_route_invalid_credentials(client: AsyncClient):
    with patch("app.routes.auth_routes.is_rate_limited", new_callable=AsyncMock) as mock_rate, \
         patch("app.routes.auth_routes.login_user", new_callable=AsyncMock) as mock_service:

        mock_rate.return_value = False
        mock_service.side_effect = HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

        response = await client.post(f"{BASE}/login", json=login_payload(password="wrongpass"))

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"


# ── Test 4: Missing password field → 422 (Pydantic validation) ────────────

@pytest.mark.asyncio
async def test_login_route_missing_field(client: AsyncClient):

    incomplete = {"email": "test@example.com"}   # password missing

    response = await client.post(f"{BASE}/login", json=incomplete)

    assert response.status_code == 422


# ── Test 5: Invalid email format → 422 ────────────────────────────────────

@pytest.mark.asyncio
async def test_login_route_invalid_email_format(client: AsyncClient):

    bad_email_payload = {"email": "not-an-email", "password": "secret123"}

    response = await client.post(f"{BASE}/login", json=bad_email_payload)

    assert response.status_code == 422