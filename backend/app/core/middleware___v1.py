# app/core/middleware.py

import jwt
from app.utils.logging import get_logger
import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from app.core.config import settings

logger = get_logger("jwt_middleware")

SECRET_KEY = settings.jwt_secret
ALGORITHM = settings.jwt_algorithm


class JWTHeartbeatMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        path = request.url.path

        logger.info(json.dumps({
            "event": "incoming_request",
            "path": path,
            "headers": dict(request.headers)
        }))

        # ✅ Public routes that bypass JWT
        public_paths = [
            "/docs",
            "/openapi.json",
            "/redoc",
            "/metrics",
            "/health",
        ]

        # ✅ Allow all /api/auth/* routes
        if path.startswith("/api/auth/"):
            logger.info(json.dumps({
                "event": "jwt_bypass",
                "reason": f"auth route {path}"
            }))
            return await call_next(request)

        if path in public_paths or path.startswith("/.well-known"):
            logger.info(json.dumps({
                "event": "jwt_bypass",
                "reason": f"public route {path}"
            }))
            return await call_next(request)

        if path.startswith("/ws"):
            logger.info(json.dumps({
                "event": "jwt_bypass",
                "reason": "WebSocket handshake"
            }))
            return await call_next(request)

        # 🔒 Enforce JWT for everything else
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            logger.warning(json.dumps({
                "event": "auth_failed",
                "reason": "missing_header"
            }))
            return JSONResponse({"detail": "Missing Authorization header"}, status_code=403)

        if not auth_header.startswith("Bearer "):
            logger.warning(json.dumps({
                "event": "auth_failed",
                "reason": "invalid_format",
                "header": auth_header
            }))
            return JSONResponse({"detail": "Invalid Authorization format"}, status_code=403)

        token = auth_header.split("Bearer ")[-1]

        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            logger.info(json.dumps({
                "event": "jwt_valid",
                "payload": payload
            }))
        except jwt.ExpiredSignatureError:
            logger.error(json.dumps({
                "event": "auth_failed",
                "reason": "expired_token"
            }))
            return JSONResponse({"detail": "Token expired"}, status_code=403)
        except jwt.InvalidTokenError as e:
            logger.error(json.dumps({
                "event": "auth_failed",
                "reason": "invalid_token",
                "error": str(e)
            }))
            return JSONResponse({"detail": "Invalid token"}, status_code=403)

        return await call_next(request)