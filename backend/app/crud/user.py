# filename: app/crud/user.py return list(result.scalars().all())  # cast to list for type safety


from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from datetime import datetime
from typing import Optional, List

from app.models.user import User, AuthSession, BrokerAccount, Subscription
from app.schemas.user import UserCreate, BrokerAccountCreate, SubscriptionCreate


# ------------------------
# User CRUD
# ------------------------

async def create_user(db: AsyncSession, user_in: UserCreate) -> User:
    user = User(
        username=user_in.username,
        email=user_in.email,
        password=user_in.password,  # TODO: hash before storing!
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalars().first()


async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalars().first()


# ------------------------
# Auth Session CRUD
# ------------------------

async def create_auth_session(db: AsyncSession, user_id: int, token: str, expires_at: datetime) -> AuthSession:
    session = AuthSession(
        user_id=user_id,
        token=token,
        expires_at=expires_at,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def get_auth_session(db: AsyncSession, token: str) -> Optional[AuthSession]:
    result = await db.execute(select(AuthSession).where(AuthSession.token == token))
    return result.scalars().first()


# ------------------------
# Broker Account CRUD
# ------------------------

async def add_broker_account(db: AsyncSession, user_id: int, broker_in: BrokerAccountCreate) -> BrokerAccount:
    broker = BrokerAccount(
        user_id=user_id,
        broker_name=broker_in.broker_name,
        credentials=broker_in.credentials,
    )
    db.add(broker)
    await db.commit()
    await db.refresh(broker)
    return broker


async def get_broker_accounts(db: AsyncSession, user_id: int) -> List[BrokerAccount]:
    result = await db.execute(select(BrokerAccount).where(BrokerAccount.user_id == user_id))
    return list(result.scalars().all())  # cast to list for type safety


# ------------------------
# Subscription CRUD
# ------------------------

async def add_subscription(db: AsyncSession, broker_account_id: int, sub_in: SubscriptionCreate) -> Subscription:
    sub = Subscription(
        broker_account_id=broker_account_id,
        exchange=sub_in.exchange,
        token=sub_in.token,
    )
    db.add(sub)
    await db.commit()
    await db.refresh(sub)
    return sub


async def list_subscriptions(db: AsyncSession, broker_account_id: int) -> List[Subscription]:
    result = await db.execute(
        select(Subscription).options(joinedload(Subscription.broker_account))
        .where(Subscription.broker_account_id == broker_account_id)
    )
    return list(result.scalars().all())  # cast to list for type safety


