# app/models/broker_credentials.py
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, ForeignKey, UniqueConstraint
from .base import Base
from app.core.crypto import cipher  # cipher.encrypt, cipher.decrypt


class BrokerCredentials(Base):
    __tablename__ = "broker_credentials"
    __table_args__ = (UniqueConstraint("broker_userid", name="uq_broker_userid"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    # Encrypted fields (stored encrypted in DB)
    broker_userid: Mapped[str] = mapped_column(String(512))  # encrypted, unique
    password: Mapped[str] = mapped_column(String(512))  # encrypted
    api_key: Mapped[str] = mapped_column(String(512))  # encrypted
    vendor_code: Mapped[str] = mapped_column(String(512))  # encrypted
    totp_secret: Mapped[str] = mapped_column(String(512))  # encrypted
    imei: Mapped[str] = mapped_column(String(512))  # encrypted
    broker_name: Mapped[str] = mapped_column(String(50))  # encrypted

    # Relationship back to User
    user = relationship("User", back_populates="broker_credentials")

    # # Convenience methods
    # def set_broker_userid(self, raw: str):
    #     self.broker_userid = cipher.encrypt(raw)

    # def get_broker_userid(self) -> str:
    #     return cipher.decrypt(self.broker_userid)

    # def set_password(self, raw: str):
    #     self.password = cipher.encrypt(raw)

    # def get_password(self) -> str:
    #     return cipher.decrypt(self.password)

    # def set_api_key(self, raw: str):
    #     self.api_key = cipher.encrypt(raw)

    # def get_api_key(self) -> str:
    #     return cipher.decrypt(self.api_key)

    # def set_vendor_code(self, raw: str):
    #     self.vendor_code = cipher.encrypt(raw)

    # def get_vendor_code(self) -> str:
    #     return cipher.decrypt(self.vendor_code)

    # def set_totp_secret(self, raw: str):
    #     self.totp_secret = cipher.encrypt(raw)

    # def get_totp_secret(self) -> str:
    #     return cipher.decrypt(self.totp_secret)

    # def set_imei(self, raw: str):
    #     self.imei = cipher.encrypt(raw)

    # def get_imei(self) -> str:
    #     return cipher.decrypt(self.imei)
