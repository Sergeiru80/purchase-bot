from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, BigInteger, DateTime, Enum, Integer, String
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base
from app.database.models.enums import PurchaseStatus


class Purchase(Base):
    __tablename__ = "purchases"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=True)
    status: Mapped[PurchaseStatus] = mapped_column(
        Enum(PurchaseStatus), default=PurchaseStatus.inactive
    )
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    close_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finish_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    products = relationship("Product", back_populates="purchase")
    orders = relationship("Order", back_populates="purchase")
    carts = relationship("Cart", back_populates="purchase")
    promo_codes = relationship("PromoCode", back_populates="purchase")
