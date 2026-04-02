#app/schemas/user.py
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Optional

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")

    model_config = ConfigDict(from_attributes=True)

    @field_validator("*", mode="before")
    def strip_and_reject_empty(cls, v, info):
        if isinstance(v, str):
            v = v.strip()
            if v == "":
                raise ValueError(f"Field '{info.field_name}' cannot be empty")
        return v

class LoginRequest(BaseModel):
    # name: str
    email: EmailStr
    password: str

    model_config = ConfigDict(from_attributes=True)

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

# 2. This represents your CUSTOM response structure
class UserStatusResponse(BaseModel):
    user: Optional[UserOut]
    status: str
    message: Optional[str]
    redirect: Optional[bool]

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

class RefreshRequest(BaseModel):
    refresh_token: str

    model_config = ConfigDict(from_attributes=True)
