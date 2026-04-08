from app.repositories.user_repository import create_user, get_user_by_email
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import UserRegister, UserLogin
from app.repositories.delivery_partner_repository import create_delivery_partner
from app.utils.redis_helper import blacklist_token
from app.enums import UserRole
from fastapi import HTTPException, status


async def register_user(data: UserRegister) -> dict:
    existing = await get_user_by_email(data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    user_dict = data.model_dump()
    user_dict["password"] = hash_password(user_dict["password"])
    user = await create_user(user_dict)
    user_id = user["id"]  # ← was str(user["_id"])

    if data.role == UserRole.delivery_partner:
        await create_delivery_partner({"user_id": user_id})

    return {"message": "Registration successful", "user_id": user_id}


async def login_user(data: UserLogin) -> dict:
    user = await get_user_by_email(data.email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not verify_password(data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({
        "sub":  user["email"],
        "role": user["role"],
        "user_id": user["id"]
    })

    return {
        "access_token": token,
        "token_type":   "bearer",
        "role":         user["role"],
        "user_id":      user["id"],  
    }


async def logout_user(token: str) -> dict:
    """Blacklist the token so it cannot be used again."""
    await blacklist_token(token, expire_seconds=3600)
    return {"message": "Logged out successfully"}