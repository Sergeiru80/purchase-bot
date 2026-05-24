from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, DECIMAL, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base
from app.database.models.enums import SurchargeType, AppliesTo, PaymentAccessType


class PaymentMethod(Base):
    __tablename__ = "payment_methods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    surcharge_type: Mapped[SurchargeType] = mapped_column(
        Enum(SurchargeType), nullable=False
    )
    surcharge_value: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    applies_to: Mapped[AppliesTo] = mapped_column(
        Enum(AppliesTo), default=AppliesTo.total
    )
    min_order_sum: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True
    )
    max_surcharge: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    orders = relationship("Order", back_populates="payment_method")
    user_categories = relationship("PaymentMethodCategory", back_populates="payment_method")


class PaymentMethodCategory(Base):
    __tablename__ = "payment_method_categories"

    payment_method_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("payment_methods.id"), primary_key=True
    )
    user_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_categories.id"), primary_key=True
    )
    access_type: Mapped[PaymentAccessType] = mapped_column(
        Enum(PaymentAccessType), default=PaymentAccessType.allowed
    )

    payment_method = relationship("PaymentMethod", back_populates="user_categories")
    user_category = relationship("UserCategory", back_populates="payment_methods")
