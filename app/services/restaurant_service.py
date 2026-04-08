from app.repositories.restaurant_repository import (
    create_restaurant as db_create,
    get_restaurant_by_id,
    get_restaurant_by_owner,
    get_all_restaurants as db_get_all,
    update_restaurant as db_update
)
from app.models.restaurant import RestaurantCreate, RestaurantUpdate
from fastapi import HTTPException, status

async def create_restaurant(data: RestaurantCreate, owner_id: str) -> dict:
    # One owner can only have one restaurant
    existing = await get_restaurant_by_owner(owner_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a registered restaurant"
        )

    restaurant_dict = data.model_dump()
    restaurant_dict["owner_id"] = owner_id
    return await db_create(restaurant_dict)


async def get_restaurant(restaurant_id: str) -> dict:
    restaurant = await get_restaurant_by_id(restaurant_id)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant not found"
        )
    return restaurant


async def get_all_restaurants(city: str = None, cuisine: str = None) -> list:
    return await db_get_all(city=city, cuisine=cuisine)


async def update_restaurant(restaurant_id: str, data: RestaurantUpdate, owner_id: str) -> dict:
    # Verify ownership before updating
    restaurant = await get_restaurant_by_id(restaurant_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    if restaurant["owner_id"] != owner_id:
        raise HTTPException(status_code=403, detail="Not your restaurant")

    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    return await db_update(restaurant_id, update_data)