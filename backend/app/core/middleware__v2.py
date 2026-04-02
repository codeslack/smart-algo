# app/core/middleware.py


from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import logging
import jwt

logger = logging.getLogger("jwt_middleware")

class JWTHeartbeatMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Log incoming request path and headers
        logger.info("Incoming request: %s", request.url.path)
        logger.info("Headers: %s", dict(request.headers))

        auth_header = request.headers.get("Authorization")
        if not auth_header:
            logger.warning("Missing Authorization header")
            return JSONResponse({"detail": "Missing Authorization header"}, status_code=403)

        if not auth_header.startswith("Bearer "):
            logger.warning("Invalid Authorization format: %s", auth_header)
            return JSONResponse({"detail": "Invalid Authorization format"}, status_code=403)

        token = auth_header.split("Bearer ")[-1]
        try:
            payload = jwt.decode(token, "your-secret-key", algorithms=["HS256"])
            logger.info("JWT payload: %s", payload)
        except jwt.ExpiredSignatureError:
            logger.error("JWT expired")
            return JSONResponse({"detail": "Token expired"}, status_code=403)
        except jwt.InvalidTokenError as e:
            logger.error("Invalid JWT: %s", e)
            return JSONResponse({"detail": "Invalid token"}, status_code=403)

        # If everything is fine, continue
        return await call_next(request)