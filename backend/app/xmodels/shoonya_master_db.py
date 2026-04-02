# app/models/ShoonyaSymToken.py
import io
import os
import zipfile
from datetime import datetime

from fastapi import Depends
from .base import Base
import pandas as pd
import requests
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String, Float, Index, delete, text
from sqlalchemy.ext.asyncio import AsyncSession

# from extensions import socketio  # Import SocketIO
from app.utils.logging import get_logger

logger = get_logger(__name__)

class ShoonyaSymToken(Base):
    __tablename__ = "shoonya_symtoken"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    symbol: Mapped[str] = mapped_column(String(100), nullable=False)
    brsymbol: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255))
    
    exchange: Mapped[str] = mapped_column(String(20), index=True) 
    brexchange: Mapped[str] = mapped_column(String(20), index=True)
    
    token: Mapped[str] = mapped_column(String(50), index=True)
    expiry: Mapped[str] = mapped_column(String(20))
    strike: Mapped[float] = mapped_column(Float)
    lotsize: Mapped[int] = mapped_column(Integer)
    instrumenttype: Mapped[str] = mapped_column(String(50))
    tick_size: Mapped[float] = mapped_column(Float)

    __table_args__ = (
        Index("idx_symbol_exchange", "symbol", "exchange"),
    )

async def delete_symtoken_table(db: AsyncSession):
    try:
        logger.info("Deleting ShoonyaSymToken Table data")
        # Use the 2.0 style delete statement
        # stmt = delete(ShoonyaSymToken)
        # await db.execute(stmt)
        # await db.commit()
        # TRUNCATE is much faster for large financial symbol tables
        await db.execute(text("TRUNCATE TABLE shoonya_symtoken"))
        await db.commit()
        logger.info("Successfully cleared ShoonyaSymToken table")
        return True
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting symtokens: {e}")
        raise

