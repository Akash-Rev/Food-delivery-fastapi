# tests/test_auth_service.py

import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from app.services.auth_service import register_user
from app.models.user import UserRegister
from app.enums import UserRole


# ── Helper: build a valid UserRegister object ──────────────────────────────

def make_register_data(role=UserRole.customer, email="test@example.com"):
    return UserRegister(
        name="Test User",
        email=email,
        phone="9876543210",
        password="secret123",
        role=role
    )


# ── Test 1: Successful registration for a regular customer ─────────────────

@pytest.mark.asyncio
async def test_register_user_success():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.create_user", new_callable=AsyncMock) as mock_create, \
         patch("app.services.auth_service.hash_password", return_value="hashed_secret"):

        # DB says: no existing user with this email
        mock_get.return_value = None

        # DB says: user created, here's the new user record
        mock_create.return_value = {"id": "user_123"}

        data = make_register_data()
        result = await register_user(data)

        assert result["message"] == "Registration successful"
        assert result["user_id"] == "user_123"

        # Verify it actually checked for existing email
        mock_get.assert_called_once_with("test@example.com")

        # Verify it called create_user with hashed password
        mock_create.assert_called_once()
        call_args = mock_create.call_args[0][0]   # first positional arg
        assert call_args["password"] == "hashed_secret"


# ── Test 2: Email already exists → should raise 400 ───────────────────────

@pytest.mark.asyncio
async def test_register_user_email_already_exists():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get:

        # DB says: user already exists
        mock_get.return_value = {"id": "existing_user", "email": "test@example.com"}

        data = make_register_data()

        with pytest.raises(HTTPException) as exc_info:
            await register_user(data)

        assert exc_info.value.status_code == 400
        assert exc_info.value.detail == "Email already registered"


# ── Test 3: Delivery partner registration also creates partner record ──────

@pytest.mark.asyncio
async def test_register_delivery_partner_creates_partner_record():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.create_user", new_callable=AsyncMock) as mock_create, \
         patch("app.services.auth_service.create_delivery_partner", new_callable=AsyncMock) as mock_partner, \
         patch("app.services.auth_service.hash_password", return_value="hashed"):

        mock_get.return_value = None
        mock_create.return_value = {"id": "driver_456"}
        mock_partner.return_value = {"user_id": "driver_456"}

        data = make_register_data(role=UserRole.delivery_partner, email="driver@example.com")
        result = await register_user(data)

        assert result["user_id"] == "driver_456"

        # For delivery_partner, create_delivery_partner MUST be called
        mock_partner.assert_called_once_with({"user_id": "driver_456"})


# ── Test 4: Customer registration does NOT create partner record ───────────

@pytest.mark.asyncio
async def test_register_customer_does_not_create_partner_record():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.create_user", new_callable=AsyncMock) as mock_create, \
         patch("app.services.auth_service.create_delivery_partner", new_callable=AsyncMock) as mock_partner, \
         patch("app.services.auth_service.hash_password", return_value="hashed"):

        mock_get.return_value = None
        mock_create.return_value = {"id": "cust_789"}

        data = make_register_data(role=UserRole.customer)
        await register_user(data)

        # For a normal customer, this should NEVER be called
        mock_partner.assert_not_called()
# ─────────────────────────────────────────────
# LOGIN SERVICE TESTS
# ─────────────────────────────────────────────

from app.services.auth_service import login_user
from app.models.user import UserLogin

def make_login_data(email="test@example.com", password="secret123"):
    return UserLogin(email=email, password=password)

# Fake user record as it comes from DB
def fake_db_user():
    return {
        "id": "user_123",
        "email": "test@example.com",
        "password": "hashed_secret",   # already hashed in DB
        "role": "customer"
    }


# ── Test 1: Successful login returns token ─────────────────────────────────

@pytest.mark.asyncio
async def test_login_user_success():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.verify_password", return_value=True) as mock_verify, \
         patch("app.services.auth_service.create_access_token", return_value="fake_jwt_token"):

        mock_get.return_value = fake_db_user()

        result = await login_user(make_login_data())

        assert result["access_token"] == "fake_jwt_token"
        assert result["token_type"] == "bearer"
        assert result["role"] == "customer"
        assert result["user_id"] == "user_123"


# ── Test 2: Email not found → 401 ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_user_email_not_found():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get:

        # DB returns nothing — email doesn't exist
        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await login_user(make_login_data())

        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Invalid email or password"


# ── Test 3: Wrong password → 401 ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_user_wrong_password():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.verify_password", return_value=False):

        mock_get.return_value = fake_db_user()

        with pytest.raises(HTTPException) as exc_info:
            await login_user(make_login_data(password="wrong_password"))

        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Invalid email or password"


# ── Test 4: verify_password is called with correct arguments ───────────────

@pytest.mark.asyncio
async def test_login_calls_verify_password_correctly():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.verify_password", return_value=True) as mock_verify, \
         patch("app.services.auth_service.create_access_token", return_value="token"):

        mock_get.return_value = fake_db_user()

        await login_user(make_login_data(password="secret123"))

        # Make sure verify_password was called with plain password + hashed DB password
        mock_verify.assert_called_once_with("secret123", "hashed_secret")


# ── Test 5: Token is created with correct payload ──────────────────────────

@pytest.mark.asyncio
async def test_login_creates_token_with_correct_payload():
    with patch("app.services.auth_service.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.services.auth_service.verify_password", return_value=True), \
         patch("app.services.auth_service.create_access_token", return_value="token") as mock_token:

        mock_get.return_value = fake_db_user()

        await login_user(make_login_data())

    
        mock_token.assert_called_once_with({
            "sub": "test@example.com",
            "role": "customer",
           "user_id" : "user_123"
        })