#app/schemas/user.py


from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Optional, List
import enum

model_config = ConfigDict(from_attributes=True)


class BrokerEnum(str, enum.Enum):
    mock = "mock"
    shoonya = "shoonya"
    angel = "angel"
    zerodha = "zerodha"

    model_config = model_config


# ------------------------
# User Schemas
# ------------------------

class UserBase(BaseModel):
    username: str
    email: EmailStr

    model_config = model_config


class UserCreate(UserBase):
    password: str

    model_config = model_config


class UserRead(UserBase):
    id: int
    created_at: Optional[str]
    updated_at: Optional[str]

    model_config = model_config


# ------------------------
# Auth Session Schemas
# ------------------------

class AuthSessionBase(BaseModel):
    token: str
    expires_at: str

    model_config = model_config


class AuthSessionRead(AuthSessionBase):
    id: int
    user_id: int
    created_at: Optional[str]

    model_config = model_config


# ------------------------
# Broker Account Schemas
# ------------------------

class BrokerAccountBase(BaseModel):
    broker_name: BrokerEnum
    credentials: dict

    model_config = model_config


class BrokerAccountCreate(BrokerAccountBase):
    pass

    model_config = model_config


class BrokerAccountRead(BrokerAccountBase):
    id: int
    user_id: int
    created_at: Optional[str]
    updated_at: Optional[str]

    model_config = model_config


# ------------------------
# Subscription Schemas
# ------------------------

class SubscriptionBase(BaseModel):
    exchange: str
    token: str

    model_config = model_config


class SubscriptionCreate(SubscriptionBase):
    pass

    model_config = model_config


class SubscriptionRead(SubscriptionBase):
    id: int
    broker_account_id: int
    created_at: Optional[str]

    model_config = model_config
