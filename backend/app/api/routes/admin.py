# file: app/api/routes/admin.py

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.security import require_admin
from app.core.db import get_db_session
from app.models.user import User

router = APIRouter()

@router.get("/admin/dashboard")
async def admin_dashboard(current_user: User = Depends(require_admin)):
    return {"message": f"Welcome admin {current_user.username}"}


@router.get("/admin/stats", dependencies=[Depends(require_admin)])
async def admin_stats(session: AsyncSession = Depends(get_db_session)):
    # Example: count users
    result = await session.execute(select(User))
    users = result.scalars().all()
    return {
        "total_users": len(users),
        "roles": {u.role.value for u in users}
    }