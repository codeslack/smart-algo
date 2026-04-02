# app/api/auth.py

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.logging import get_logger
from app.core.config import settings
from app.core.auth_session import (
    get_current_user,
)
from app.crud.user import get_user_by_id
from app.core.db import get_db_session

from app.models.user import User
from app.crud.shoonya_master_crud import sync_shoonya_symbols
from app.services.shoonya_sync import sync_master_contract

# Initialize logger
logger = get_logger(__name__)

router = APIRouter(prefix="/api/test", tags=["test-mode"])


@router.get("/me")
async def read_users_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    user = await get_user_by_id(db, current_user.id)


    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user": user,
        "status": "success",
        "message": "authenticated",
    }

# shoonya database testing

# delete method test
@router.get("/delete")
async def read_users_me(
    db: AsyncSession = Depends(get_db_session),
):
    stat = await sync_shoonya_symbols(db=db)



    return {
        "user": stat,
        "status": "success",
        "message": "authenticated",
    }


@router.post("/shoonya/sync")
async def trigger_sync(bt: BackgroundTasks, db: AsyncSession = Depends(get_db_session)):
    bt.add_task(sync_master_contract, db)
    return {"status": "started"}



