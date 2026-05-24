from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DECIMAL, DateTime, Enum, ForeignKey, Integer, String, Index
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base
from app.database.models.enums import OrderStatus


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    purchase_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("purchases.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    payment_method_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("payment_methods.id"), nullable=True
    )
    delivery_promo_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("promo_codes.id"), nullable=True
    )
    product_promo_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("promo_codes.id"), nullable=True
    )
    items_sum: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    items_discount: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), default=0)
    delivery_price: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), default=0)
    delivery_discount: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), default=0)
    payment_extra: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), default=0)
    total: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.created
    )
    comment: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    purchase = relationship("Purchase", back_populates="orders")
    user = relationship("User", back_populates="orders")
    payment_method = relationship("PaymentMethod", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")
    promo_usages = relationship("PromoUsage", back_populates="order")

    __table_args__ = (
        Index("ix_orders_purchase_user", "purchase_id", "user_id"),
        Index("ix_orders_status", "status"),
        Index("ix_orders_purchase_status", "purchase_id", "status"),
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("orders.id"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("products.id"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    total_price: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    partial_issued: Mapped[bool] = mapped_column(Boolean, default=True)
    partial_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
