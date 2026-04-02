from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime, timedelta
import secrets

from app.core.db import get_db_session
from app.models.user import User, AuthSession
from app.schemas.user import AuthSessionRead
from app.core.security import verify_password

router = APIRouter()


@router.post("/login", response_model=AuthSessionRead)
async def login(
    username: str, password: str, session: AsyncSession = Depends(get_db_session)
):
    result = await session.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=8)

    auth_session = AuthSession(
        user_id=user.id,
        token=token,
        expires_at=expires_at,
    )
    session.add(auth_session)
    await session.commit()
    await session.refresh(auth_session)
    return auth_session
