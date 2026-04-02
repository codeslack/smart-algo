# filename: app/api/broker/__init__.py

from fastapi import APIRouter
from app.api.broker import credentials

router = APIRouter(prefix="/api/broker", tags=["broker"])

router.include_router(credentials.router)