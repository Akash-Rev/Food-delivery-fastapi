from fastapi import APIRouter, Depends, Request, HTTPException, status
from app.models.user import UserRegister, UserLogin
from app.services.auth_service import register_user, login_user, logout_user
from app.dependencies.auth import get_current_user, oauth2_scheme
from app.utils.redis_helper import is_rate_limited

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register")
async def register(data: UserRegister, request: Request):
    # Rate limit by IP — max 10 registrations per minute
    ip = request.client.host
    if await is_rate_limited(f"register:{ip}", max_requests=10, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )
    return await register_user(data)


@router.post("/login")
async def login(data: UserLogin, request: Request):
    # Rate limit login attempts — max 5 per minute per IP
    ip = request.client.host
    if await is_rate_limited(f"login:{ip}", max_requests=5, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later."
        )
    return await login_user(data)


@router.post("/logout")
async def logout(
    token: str = Depends(oauth2_scheme),
    current_user: dict = Depends(get_current_user)
):
    return await logout_user(token)
