# file: app/core/db.py


from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from typing import AsyncGenerator

from app.core.config import settings

# ---------------------------
# Database engine & sessionmaker
# ---------------------------
engine = create_async_engine(
    settings.database_url,
    echo=settings.app_debug,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ---------------------------
# Dependency for FastAPI routes
# ---------------------------
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields a DB session.
    Use with Depends(get_db_session) inside routes.
    """
    async with AsyncSessionLocal() as session:
        yield session
