# filepath: tests/test_security.py

import pytest
from datetime import timedelta
from fastapi import HTTPException

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    require_role,
    require_admin,
)
from app.models.user import User, RoleEnum

# ------------------------
# Password helpers
# ------------------------
def test_password_hash_and_verify():
    raw = "secret"
    hashed = hash_password(raw)
    assert verify_password(raw, hashed)
    assert not verify_password("wrong", hashed)

# ------------------------
# JWT helpers
# ------------------------
def test_access_token_creation_and_decoding():
    token = create_access_token({"sub": "123", "role": "user"}, expires_delta=timedelta(minutes=1))
    payload = decode_token(token, "access")
    assert payload["sub"] == "123"
    assert payload["role"] == "user"
    assert payload["type"] == "access"

def test_refresh_token_creation_and_decoding():
    token = create_refresh_token({"sub": "456", "role": "admin"})
    payload = decode_token(token, "refresh")
    assert payload["sub"] == "456"
    assert payload["role"] == "admin"
    assert payload["type"] == "refresh"

def test_invalid_token_type_raises():
    token = create_access_token({"sub": "789"})
    with pytest.raises(HTTPException) as exc:
        decode_token(token, "refresh")
    assert exc.value.status_code == 401

# ------------------------
# RBAC helpers
# ------------------------
@pytest.mark.asyncio
async def test_require_role_allows_correct_role():
    user = User(id=1, username="u", email="u@example.com", password="x", role=RoleEnum.admin)
    checker = require_role(RoleEnum.admin)
    result = await checker(user)
    assert result == user

@pytest.mark.asyncio
async def test_require_role_blocks_wrong_role():
    user = User(id=2, username="u2", email="u2@example.com", password="x", role=RoleEnum.user)
    checker = require_role(RoleEnum.admin)
    with pytest.raises(HTTPException) as exc:
        await checker(user)
    assert exc.value.status_code == 403

@pytest.mark.asyncio
async def test_require_admin_allows_admin():
    user = User(id=3, username="admin", email="a@example.com", password="x", role=RoleEnum.admin)
    result = await require_admin(user)
    assert result == user

@pytest.mark.asyncio
async def test_require_admin_blocks_non_admin():
    user = User(id=4, username="normal", email="n@example.com", password="x", role=RoleEnum.user)
    with pytest.raises(HTTPException) as exc:
        await require_admin(user)
    assert exc.value.status_code == 403
