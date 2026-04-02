# filename: app/core/auth_session.py
from fastapi import Depends, Request, HTTPException, WebSocket, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from jose import jwt, JWTError
import bcrypt
import secrets
import hashlib
import pytz

from app.core.config import settings
from app.core.db import get_db_session
from app.models.user import User

from app.utils.logging import get_logger

logger = get_logger(__name__)


# ---------------------------
# User Password hashing utilities
# ---------------------------
def hash_password(password: str) -> str:
    """Hash user password with bcrypt (slow, salted)."""
    hashed_bytes = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed_bytes.decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Verify raw password against bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


# ---------------------------
# JWT token utilities
# ---------------------------
def get_session_expiry_time():
    """Get session expiry time set to 3 AM IST next day"""
    now_utc = datetime.now(pytz.timezone("UTC"))
    now_ist = now_utc.astimezone(pytz.timezone("Asia/Kolkata"))

    # Get configured expiry time or default to 3 AM
    expiry_time = settings.session_expiry_time
    hour, minute = map(int, expiry_time.split(":"))

    target_time_ist = now_ist.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # If current time is past target time, set expiry to next day
    if now_ist > target_time_ist:
        target_time_ist += timedelta(days=1)

    remaining_time = target_time_ist - now_ist
    logger.debug(f"Session expiry time set to: {target_time_ist}")
    return remaining_time


def create_access_token(data: dict):
    """Create JWT access token with IST-aware expiry."""

    to_encode = data.copy()

    now_utc = datetime.now(pytz.timezone("UTC"))
    expire = now_utc + (timedelta(minutes=settings.jwt_expires_min))

    to_encode.update({"iat": int(now_utc.timestamp())})  # issued-at as Unix timestamp
    to_encode.update({"exp": int(expire.timestamp())})  # expiry as Unix timestamp

    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


# ---------------------------
# Refresh Token utilities
# ---------------------------
def create_refresh_token() -> str:
    """Generate a raw refresh token string (to return to client)."""
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    """Hash refresh token before storing in DB using SHA-256."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_refresh_token(token: str, hashed: str) -> bool:
    """Verify raw refresh token against stored SHA-256 hash."""
    return hash_refresh_token(token) == hashed


# Define the common exception once
credentials_exception = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


# ---------------------------
# Current user dependency
# ---------------------------
async def get_current_user(
    request: Request, db: AsyncSession = Depends(get_db_session)
) -> User:
    """
    Dependency to get the currently logged-in user.
    1. Checks 'Authorization' Header (Bearer Token)
    2. Checks 'access_token' Cookie
    3. Decodes JWT and fetches User from Database
    """
    token = None

    # 1. Try to get token from Authorization Header (Standard for React/Mobile)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]

    # 2. Fallback to Cookie (If you're still using Flask-style browser sessions)
    if not token:
        token = request.cookies.get("access_token")

    if not token:
        logger.warning("No authentication token found in headers or cookies")
        raise credentials_exception

    try:
        # 3. Decode the JWT
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )

        # 'sub' usually contains the User ID
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception

        user_id = int(user_id_str)

    except (JWTError, ValueError, TypeError) as e:
        logger.error(f"JWT Decode Error: {e}")
        raise credentials_exception

    # 4. Fetch the actual User object from the database
    # This allows you to use 'current_user.id' or 'current_user.username' in routes
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        logger.error(f"User with ID {user_id} not found in database")
        raise credentials_exception

    return user


async def get_current_user_ws(websocket: WebSocket) -> int:
    """
    Dependency for WebSocket routes.
    Reads JWT from cookies and returns user_id.
    """
    token = websocket.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        sub = payload.get("sub")
        if sub is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return int(sub)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
