# app/api/auth.py

from fastapi import APIRouter, Request, Response, Depends, status, HTTPException
from datetime import datetime, timedelta
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
import pytz

from app.utils.logging import get_logger
from app.core.config import settings
from app.core.auth_session import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    verify_refresh_token,
    get_current_user,
)
from app.crud.user import get_user_by_id
from app.crud.broker_credential_crud import get_userid_by_id
from app.core.db import get_db_session

from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.schemas.user import UserOut, UserStatusResponse, UserCreate, LoginRequest

# Initialize logger
logger = get_logger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/me", response_model=UserStatusResponse)
async def read_users_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    user = await get_user_by_id(db, current_user.id)
    brokerConfig = await get_userid_by_id(db, current_user.id)

    if brokerConfig is not None:
        logger.info(f"ID: {user.id}")
        logger.info(f"Name: {user.name}")
        logger.info(f"brokerConfig: {brokerConfig.user_id}")

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not brokerConfig:
        return {
            "user": user,
            "status": "error",
            "message": "Please complete initial setup first.",
            "redirect": True,
        }
    return {
        "user": user,
        "status": "success",
        "message": "authenticated",
        "redirect": False,
    }


# ---------------------------
# REGISTER
# ---------------------------
@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db_session)):
    res = await db.execute(select(User).where(User.email == payload.email))
    if res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create dummy Broker credential for testing/demo
    # dummy_cred = BrokerCredentials(
    #     user_id=user.id,
    #     broker_userid="FXXXXXX",
    #     password="123456",
    #     api_key="DUMMY_KEY",
    #     totp_secret="DUMMY_SECRET",
    #     vendor_code="DUMMY_ACCOUNT",
    #     imei="abcd1234",
    # )
    # db.add(dummy_cred)
    # await db.commit()

    return user


# ---------------------------
# LOGIN
# ---------------------------
@router.post("/login")
async def login(
    request: Request,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db_session),
    response: Response = None,
):
    res = await db.execute(select(User).where(User.email == payload.email))
    user = res.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid email or password")

    # Prepare the 'data' dictionary
    token_payload = {
        "sub": str(user.id),  # Use ID as 'sub' (best practice)
        # "broker": broker      # Extra info you want in the token
    }
    # 3. Create Token
    token = create_access_token(data=token_payload)
    raw_refresh = create_refresh_token()
    hashed_refresh = hash_refresh_token(raw_refresh)

    now_utc = datetime.now(pytz.timezone("UTC"))

    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hashed_refresh,
        expires_at=datetime.now(pytz.timezone("UTC")) + (timedelta(days=7)),
    )
    db.add(refresh_token)
    await db.commit()

    # ✅ set JWT as cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",  # lax
        secure=False,  # set True in production with HTTPS
        max_age=60 * 60 * 24,  # 1 day
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "refresh_token": raw_refresh,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            # "role": user.role,
        },
    }


# ---------------------------
# LOGOUT
# ---------------------------
@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Clear cookie
    response.delete_cookie(
        key="access_token",
        httponly=True,
        samesite="lax",
        secure=False,
    )

    # Delete refresh tokens for user
    await db.execute(delete(RefreshToken).where(RefreshToken.user_id == current_user.id))
    await db.commit()

    # Force disconnect WS
    # await manager.force_disconnect(user_id)

    return {"status": "ok", "message": "Logged out"}
