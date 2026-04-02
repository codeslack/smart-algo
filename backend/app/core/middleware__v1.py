# app/core/middleware.py
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta, timezone

from app.utils.logging import get_logger
from app.core.db import AsyncSessionLocal
from app.core.config import settings
from app.models.user import User
from app.models.broker_session import BrokerSession

logger = get_logger(__name__)

class JWTHeartbeatMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
                email: str = payload.get("sub")
                if email:
                    logger.info(f"heartbet find email {email}")
                    async with AsyncSessionLocal() as db:
                        res = await db.execute(select(User).where(User.email == email))
                        user = res.scalar_one_or_none()
                        if user:
                            # find active BrokerSession for this user
                            res = await db.execute(
                                select(BrokerSession).where(BrokerSession.user_id == user.id)
                            )
                            session = res.scalar_one_or_none()
                            if session:
                                # heartbeat: extend expiry
                                session.expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expires_min)
                                await db.commit()
            except JWTError:
                logger.info(f"heartbet some error")
                pass  # ignore invalid tokens

        response = await call_next(request)
        return response