from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DECIMAL, DateTime, Enum, ForeignKey, Integer, String, Index
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base
from app.database.models.enums import PromoType, PromoAppliesTo, PromoUsageType


class PromoCode(Base):
    __tablename__ = "promo_codes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[PromoType] = mapped_column(Enum(PromoType), nullable=False)
    value: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    applies_to: Mapped[PromoAppliesTo] = mapped_column(
        Enum(PromoAppliesTo), nullable=False
    )
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("product_categories.id"), nullable=True
    )
    product_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("products.id"), nullable=True
    )
    min_order_sum: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True
    )
    max_discount: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True
    )
    usage_type: Mapped[PromoUsageType] = mapped_column(
        Enum(PromoUsageType), default=PromoUsageType.unlimited
    )
    usage_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    used_count: Mapped[int] = mapped_column(Integer, default=0)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    purchase_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("purchases.id"), nullable=True
    )
    combinable: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    purchase = relationship("Purchase", back_populates="promo_codes")
    usages = relationship("PromoUsage", back_populates="promo")
    user_categories = relationship("PromoCodeCategory", back_populates="promo_code")

    __table_args__ = (
        Index("ix_promo_codes_code_active", "code", "active"),
        Index("ix_promo_codes_purchase_id", "purchase_id"),
    )


class PromoCodeCategory(Base):
    __tablename__ = "promo_code_categories"

    promo_code_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("promo_codes.id"), primary_key=True
    )
    user_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_categories.id"), primary_key=True
    )

    promo_code = relationship("PromoCode", back_populates="user_categories")
    user_category = relationship("UserCategory", back_populates="promo_codes")


class PromoUsage(Base):
    __tablename__ = "promo_usage"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    promo_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("promo_codes.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    order_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("orders.id"), nullable=True
    )
    discount_amount: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    promo = relationship("PromoCode", back_populates="usages")
    user = relationship("User", back_populates="promo_usages")
    order = relationship("Order", back_populates="promo_usages")
