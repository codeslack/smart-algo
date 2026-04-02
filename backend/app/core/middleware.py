# file: app/core/middleware.py


from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from jose import JWTError, jwt

from app.utils.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)

class JWTExpiryMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        user_info = {"id": None, "username": "anonymous", "role": "guest"}

        # Extract token from Authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
                user_info["id"] = payload.get("sub")
                user_info["username"] = payload.get("username", "unknown")
                user_info["role"] = payload.get("role", "user")
            except JWTError:
                logger.warning("Invalid JWT token in request")
                raise HTTPException(status_code=401, detail="Token expired or invalid")

        logger.info(f"{request.method} {request.url.path} by {user_info['username']} (role={user_info['role']})")

        response = await call_next(request)
        return response
