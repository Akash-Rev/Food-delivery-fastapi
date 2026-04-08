from fastapi import APIRouter, Depends, Query, HTTPException
from app.models.restaurant import RestaurantCreate, RestaurantUpdate
from app.services.restaurant_service import (
    create_restaurant, get_restaurant,
    get_all_restaurants, update_restaurant
)
from app.dependencies.auth import get_current_user, require_role
from app.enums import UserRole

router = APIRouter(prefix="/restaurants", tags=["Restaurants"])

# Public — anyone can browse
@router.get("/")
async def browse_restaurants(
    city: str = Query(None),
    cuisine: str = Query(None)
):
    return await get_all_restaurants(city=city, cuisine=cuisine)
@router.get("/mine")
async def get_my_restaurant(
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    owner_id = str(current_user["id"])
    restaurants = await get_all_restaurants()
    for r in restaurants:
        if str(r.get("owner_id")) == owner_id:
            return r
    raise HTTPException(status_code=404, detail="No restaurant found for this owner")

@router.get("/{restaurant_id}")
async def get_one_restaurant(restaurant_id: str):
    return await get_restaurant(restaurant_id)

@router.post("/")
async def register_restaurant(
    data: RestaurantCreate,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await create_restaurant(data, owner_id=str(current_user["id"]))

@router.put("/{restaurant_id}")
async def edit_restaurant(
    restaurant_id: str,
    data: RestaurantUpdate,
    current_user: dict = Depends(require_role(UserRole.restaurant_owner))
):
    return await update_restaurant(restaurant_id, data, owner_id=str(current_user["id"]))