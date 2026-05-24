from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, BigInteger, DECIMAL, ForeignKey, Integer, String, Index
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base


class ProductCategory(Base):
    __tablename__ = "product_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    products = relationship("Product", back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    purchase_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("purchases.id"), nullable=False
    )
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("product_categories.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    price: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    purchase_price: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True
    )
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    stock_quantity: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True
    )
    photo_file_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    purchase = relationship("Purchase", back_populates="products")
    category = relationship("ProductCategory", back_populates="products")
    cart_items = relationship("Cart", back_populates="product")
    order_items = relationship("OrderItem", back_populates="product")

    __table_args__ = (
        Index("ix_products_purchase_active", "purchase_id", "active"),
        Index("ix_products_is_deleted", "is_deleted"),
    )
