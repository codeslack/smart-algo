# file: app/api/routes/auth_sessions.py


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime, timedelta
import secrets

from app.core.db import get_db_session
from app.models.user import AuthSession, User
from app.schemas.user import AuthSessionCreate, AuthSessionRead

router = APIRouter()

@router.post("/auth-sessions", response_model=AuthSessionRead)
async def create_auth_session(data: AuthSessionCreate, session: AsyncSession = Depends(get_db_session)):
    # verify user exists
    result = await session.execute(select(User).where(User.id == data.user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # generate token if not provided
    token = data.token or secrets.token_urlsafe(32)

    new_session = AuthSession(
        user_id=data.user_id,
        token=token,
        expires_at=data.expires_at,
    )
    session.add(new_session)
    await session.commit()
    await session.refresh(new_session)
    return new_session

@router.get("/auth-sessions/{user_id}", response_model=list[AuthSessionRead])
async def list_auth_sessions(user_id: int, session: AsyncSession = Depends(get_db_session)):
    result = await session.execute(select(AuthSession).where(AuthSession.user_id == user_id))
    return result.scalars().all()
