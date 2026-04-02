#app/schemas/user.py


from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


model_config = ConfigDict(from_attributes=True)


class RoleEnum(str, Enum):
    user = "user"
    admin = "admin"

# ------------------------
# Broker Enum Schema
# ------------------------
class BrokerEnum(str, Enum):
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
    role: RoleEnum = RoleEnum.user   # default role


class UserRead(UserBase):
    id: int
    role: RoleEnum
    created_at: datetime
    updated_at: datetime


# ------------------------
# Auth Session Schemas
# ------------------------
class AuthSessionBase(BaseModel):
    token: str
    expires_at: datetime

    model_config = model_config


class AuthSessionCreate(AuthSessionBase):
    user_id: int


class AuthSessionRead(AuthSessionBase):
    id: int
    user_id: int
    created_at: datetime


# ------------------------
# Broker Account Schemas
# ------------------------
class BrokerAccountBase(BaseModel):
    broker_name: BrokerEnum
    credentials: Dict

    model_config = model_config


class BrokerAccountCreate(BrokerAccountBase):
    user_id: int


class BrokerAccountRead(BrokerAccountBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


# ------------------------
# Subscription Schemas
# ------------------------
class SubscriptionBase(BaseModel):
    exchange: str
    token: str

    model_config = model_config


class SubscriptionCreate(SubscriptionBase):
    broker_account_id: int


class SubscriptionRead(SubscriptionBase):
    id: int
    broker_account_id: int
    created_at: datetime
