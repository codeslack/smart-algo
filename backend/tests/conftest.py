# filepath: tests/conftest.py


import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models.base import Base
from app.main import app  # Import your FastAPI app
from app.core.db import get_db_session

# In-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create a single engine for the entire test session."""
    engine = create_async_engine(TEST_DATABASE_URL, future=True, echo=False)
    
    async with engine.begin() as conn:
        # Create all tables once per session
        await conn.run_sync(Base.metadata.create_all)
        
    yield engine
    await engine.dispose()

@pytest_asyncio.fixture(scope="function")
async def async_session(test_engine):
    """Create a new database session for each test function."""
    # Use async_sessionmaker to fix the __aenter__ / Session type error
    session_factory = async_sessionmaker(
        test_engine, 
        expire_on_commit=False, 
        class_=AsyncSession
    )
    
    async with session_factory() as session:
        yield session
        # Ensures tests stay isolated by rolling back any changes
        await session.rollback()

@pytest_asyncio.fixture(autouse=True)
async def override_get_db_session(async_session):
    """Automatically swap the real DB dependency with our test session."""
    async def _get_test_session():
        yield async_session
    
    # FastAPI's preferred way to mock dependencies
    app.dependency_overrides[get_db_session] = _get_test_session
    yield
    # Clean up after each test to avoid bleeding into other tests
    app.dependency_overrides.clear()
