# app/models/broker_session.py
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, DateTime, ForeignKey
from datetime import datetime

from .base import Base

class BrokerSession(Base):
    __tablename__ = "broker_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    broker_userid: Mapped[str] = mapped_column(String(50))       # needed for set_session
    broker_name: Mapped[str] = mapped_column(String(50))  # encrypted
    auth_token: Mapped[str] = mapped_column(String(255), unique=True)
    feed_token: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user = relationship("User", back_populates="broker_sessions")