# file: app/api/routes/broker_accounts.py


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.db import get_db_session
from app.models.user import BrokerAccount, User
from app.schemas.user import BrokerAccountCreate, BrokerAccountRead

router = APIRouter()

@router.post("/broker-accounts", response_model=BrokerAccountRead)
async def create_broker_account(data: BrokerAccountCreate, session: AsyncSession = Depends(get_db_session)):
    # verify user exists
    result = await session.execute(select(User).where(User.id == data.user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    new_account = BrokerAccount(
        user_id=data.user_id,
        broker_name=data.broker_name,
        credentials=data.credentials,
    )
    session.add(new_account)
    await session.commit()
    await session.refresh(new_account)
    return new_account

@router.get("/broker-accounts/{user_id}", response_model=list[BrokerAccountRead])
async def list_broker_accounts(user_id: int, session: AsyncSession = Depends(get_db_session)):
    result = await session.execute(select(BrokerAccount).where(BrokerAccount.user_id == user_id))
    return result.scalars().all()

