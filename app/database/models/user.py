from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, BigInteger, DateTime, DECIMAL, Enum, Float, ForeignKey, Integer, String, Index
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base
from app.database.models.enums import DeliveryType, AdminRole, TariffType, ReferralStatus, BonusType, BlockReason


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    username: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    delivery_type: Mapped[DeliveryType] = mapped_column(
        Enum(DeliveryType), default=DeliveryType.courier
    )
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    pickup_point_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("pickup_points.id"), nullable=True
    )
    agreement_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    agreement_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    agreement_version: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    language_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("user_categories.id"), nullable=True
    )
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    admin_role: Mapped[Optional[AdminRole]] = mapped_column(
        Enum(AdminRole), nullable=True
    )
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    block_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    block_expires: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    referral_code: Mapped[Optional[str]] = mapped_column(
        String(50), unique=True, nullable=True
    )
    referred_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    registration_date: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    category = relationship("UserCategory", back_populates="users")
    pickup_point = relationship("PickupPoint", back_populates="users")
    cart_items = relationship("Cart", back_populates="user")
    orders = relationship("Order", back_populates="user")
    referrals_given = relationship(
        "Referral",
        foreign_keys="Referral.inviter_user_id",
        back_populates="inviter",
    )
    referrals_received = relationship(
        "Referral",
        foreign_keys="Referral.invited_user_id",
        back_populates="invited",
    )
    balance = relationship("UserBalance", uselist=False, back_populates="user")
    promo_usages = relationship("PromoUsage", back_populates="user")
    subscriptions = relationship("Subscription", back_populates="user")
    subscription_payments = relationship("SubscriptionPayment", back_populates="user")

    __table_args__ = (
        Index("ix_users_telegram_id", "telegram_id"),
        Index("ix_users_referred_by", "referred_by"),
        Index("ix_users_category_id", "category_id"),
    )


class UserCategory(Base):
    __tablename__ = "user_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    delivery_tariff_type = mapped_column(Enum(TariffType), nullable=False)
    delivery_value: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    referral_bonus_multiplier: Mapped[Decimal] = mapped_column(
        DECIMAL(5, 2), default=1.0
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    users = relationship("User", back_populates="category")
    promo_codes = relationship("PromoCodeCategory", back_populates="user_category")
    payment_methods = relationship("PaymentMethodCategory", back_populates="user_category")


class UserBalance(Base):
    __tablename__ = "user_balances"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), primary_key=True
    )
    points_balance: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    user = relationship("User", back_populates="balance")


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    inviter_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    invited_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[ReferralStatus] = mapped_column(
        Enum(ReferralStatus), default=ReferralStatus.registered
    )
    bonus_type: Mapped[Optional[BonusType]] = mapped_column(
        Enum(BonusType), nullable=True
    )
    bonus_value: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    inviter = relationship(
        "User", foreign_keys=[inviter_user_id], back_populates="referrals_given"
    )
    invited = relationship(
        "User", foreign_keys=[invited_user_id], back_populates="referrals_received"
    )
