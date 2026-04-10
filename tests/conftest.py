# tests/conftest.py

import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from app.dependencies.auth import get_current_user
from app.enums import UserRole

def fake_owner():
    return {"id": "owner_001", "email": "owner@example.com", "role": "restaurant_owner"}

@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

@pytest.fixture
async def owner_client():
    # Tell FastAPI: whenever get_current_user is needed, return fake_owner instead
    app.dependency_overrides[get_current_user] = fake_owner

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    # IMPORTANT: clean up after each test
    app.dependency_overrides.clear()