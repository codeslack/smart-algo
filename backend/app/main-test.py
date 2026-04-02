import logging
from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings

# 1. Setup Logging
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

# 2. Database Engine & Session Factory
# Note: settings.database_url uses the logic we verified
engine = create_async_engine(settings.database_url, echo=settings.app_debug)
AsyncSessionLocal = async_sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

app = FastAPI(title="Smart Algo API")

# 3. DB Dependency
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@app.on_event("startup")
async def startup_event():
    """Verify DB connection on startup."""
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        logger.info(f"Successfully connected to {settings.db_connection} at {settings.db_host}")
    except Exception as e:
        logger.error(f"DATABASE CONNECTION FAILED: {e}")
        # In production, you might want to raise an error here to stop the container
        # raise e

@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """API endpoint to check DB status."""
    result = await db.execute(text("SELECT version();"))
    db_version = result.scalar()
    return {
        "status": "online",
        "database": settings.db_connection,
        "version": db_version,
        "mode": settings.default_mode
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
