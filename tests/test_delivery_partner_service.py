import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import HTTPException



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


@pytest.mark.asyncio
async def test_register_partner_success():
    """New user_id → partner profile created and returned."""
    from app.services.delivery_partner_service import register_partner

    mock_data = MagicMock()
    mock_data.model_dump.return_value = {"vehicle_type": "bike"}

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.delivery_partner_service.db_create",
        new_callable=AsyncMock,
        return_value=fake_partner(),
    ) as mock_create:
        result = await register_partner(mock_data, user_id="user_001")

    assert result["user_id"] == "user_001"
    mock_create.assert_awaited_once()


@pytest.mark.asyncio
async def test_register_partner_already_exists():
    """Existing profile → raises 400."""
    from app.services.delivery_partner_service import register_partner

    mock_data = MagicMock()
    mock_data.model_dump.return_value = {"vehicle_type": "bike"}

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=fake_partner(),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await register_partner(mock_data, user_id="user_001")

    assert exc_info.value.status_code == 400
    assert "already exists" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_register_partner_passes_user_id_in_dict():
    """user_id is injected into the dict before insert."""
    from app.services.delivery_partner_service import register_partner

    mock_data = MagicMock()
    mock_data.model_dump.return_value = {"vehicle_type": "bike"}

    captured = {}

    async def fake_create(data):
        captured.update(data)
        return fake_partner()

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.delivery_partner_service.db_create",
        side_effect=fake_create,
    ):
        await register_partner(mock_data, user_id="user_abc")

    assert captured["user_id"] == "user_abc"



@pytest.mark.asyncio
async def test_update_location_success():
    """Existing partner → location updated, success message returned."""
    from app.services.delivery_partner_service import update_location

    mock_loc = MagicMock()
    mock_loc.latitude = 12.9716
    mock_loc.longitude = 77.5946

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=fake_partner(),
    ), patch(
        "app.services.delivery_partner_service.db_update_location",
        new_callable=AsyncMock,
    ) as mock_update:
        result = await update_location("user_001", mock_loc)

    assert result == {"message": "Location updated"}
    mock_update.assert_awaited_once_with("partner_doc_001", 12.9716, 77.5946)


@pytest.mark.asyncio
async def test_update_location_partner_not_found():
    """No partner profile → raises 404."""
    from app.services.delivery_partner_service import update_location

    mock_loc = MagicMock()
    mock_loc.latitude = 12.9716
    mock_loc.longitude = 77.5946

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=None,
    ):
        with pytest.raises(HTTPException) as exc_info:
            await update_location("user_999", mock_loc)

    assert exc_info.value.status_code == 404
    assert "not found" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_toggle_availability_true():
    """Set availability to True → success message returned."""
    from app.services.delivery_partner_service import toggle_availability

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=fake_partner(),
    ), patch(
        "app.services.delivery_partner_service.db_toggle",
        new_callable=AsyncMock,
    ) as mock_toggle:
        result = await toggle_availability("user_001", True)

    assert result == {"message": "Availability set to True"}
    mock_toggle.assert_awaited_once_with("partner_doc_001", True)


@pytest.mark.asyncio
async def test_toggle_availability_false():
    """Set availability to False → success message returned."""
    from app.services.delivery_partner_service import toggle_availability

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=fake_partner(),
    ), patch(
        "app.services.delivery_partner_service.db_toggle",
        new_callable=AsyncMock,
    ) as mock_toggle:
        result = await toggle_availability("user_001", False)

    assert result == {"message": "Availability set to False"}
    mock_toggle.assert_awaited_once_with("partner_doc_001", False)


@pytest.mark.asyncio
async def test_toggle_availability_partner_not_found():
    """No partner profile → raises 404."""
    from app.services.delivery_partner_service import toggle_availability

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=None,
    ):
        with pytest.raises(HTTPException) as exc_info:
            await toggle_availability("user_999", True)

    assert exc_info.value.status_code == 404
    assert "not found" in exc_info.value.detail.lower()



@pytest.mark.asyncio
async def test_upload_license_partner_not_found():
    """No partner profile → raises 404 before upload attempt."""
    from app.services.delivery_partner_service import upload_license

    mock_file = MagicMock()

    with patch(
        "app.services.delivery_partner_service.get_partner_by_user_id",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.delivery_partner_service.upload_document",
        new_callable=AsyncMock,
    ) as mock_upload:
        with pytest.raises(HTTPException) as exc_info:
            await upload_license("user_999", mock_file)

    assert exc_info.value.status_code == 404
    mock_upload.assert_not_awaited()  # upload should never be called

