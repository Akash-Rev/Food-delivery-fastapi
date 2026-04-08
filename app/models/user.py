from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from app.enums import UserRole

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str
    role: UserRole
    address: Optional[str] = None
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    
class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    role: UserRole
    address: Optional[str] = None
    city: Optional[str] = None
    created_at: datetime