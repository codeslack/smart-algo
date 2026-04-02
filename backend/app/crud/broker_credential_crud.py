# filename: app/crud/broker_credential_crud.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.broker_credentials import BrokerCredentials
from app.models.broker_session import BrokerSession


async def get_userid_by_id(db: AsyncSession, user_id: int) -> BrokerCredentials | None:
    result = await db.execute(
        select(BrokerCredentials).where(BrokerCredentials.user_id == user_id)
    )
    return result.scalars().first()


async def get_authToken_by_broker_id(db: AsyncSession, user_id: str) -> str | None:
    """Pass user_id (which is broker_userid in DB) and get the auth_token for that broker session."""
    # Select only the auth_token column
    result = await db.scalar(
        select(BrokerSession.auth_token).where(BrokerSession.broker_userid == user_id)
    )
    return result


# async def get_user_by_broker_id(db: AsyncSession, broker_id: str) -> BrokerCredentials | None:
#     result = await db.execute(select(BrokerCredentials).where(BrokerCredentials.email == email))
#     return result.scalars().first()
