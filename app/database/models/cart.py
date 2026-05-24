from decimal import Decimal
from typing import Optional

from sqlalchemy import BigInteger, DECIMAL, ForeignKey, String, Index
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base


class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    purchase_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("purchases.id"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("products.id"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    total_price: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    user = relationship("User", back_populates="cart_items")
    purchase = relationship("Purchase", back_populates="carts")
    product = relationship("Product", back_populates="cart_items")

    __table_args__ = (
        Index("ix_carts_user_purchase", "user_id", "purchase_id"),
        Index("ix_carts_product_id", "product_id"),
    )
