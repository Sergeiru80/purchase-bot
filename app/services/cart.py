from __future__ import annotations

from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Cart, Product, Purchase, PurchaseStatus, User
from app.utils.helpers import max_zero


async def get_cart_items(
    session: AsyncSession, user_id: int, purchase_id: int
) -> List[Cart]:
    result = await session.execute(
        select(Cart).where(
            Cart.user_id == user_id, Cart.purchase_id == purchase_id
        )
    )
    return list(result.scalars().all())


async def add_to_cart(
    session: AsyncSession,
    user_id: int,
    purchase_id: int,
    product_id: int,
    quantity: Decimal,
) -> Tuple[Cart, bool]:
    existing = await session.execute(
        select(Cart).where(
            Cart.user_id == user_id,
            Cart.purchase_id == purchase_id,
            Cart.product_id == product_id,
        )
    )
    cart_item = existing.scalar_one_or_none()

    product_result = await session.execute(
        select(Product).where(Product.id == product_id)
    )
    product = product_result.scalar_one_or_none()
    if not product:
        raise ValueError("РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ")

    unit_price = product.price
    total_price = (quantity * unit_price).quantize(Decimal("0.01"))

    if cart_item:
        new_qty = cart_item.quantity + quantity
        cart_item.quantity = new_qty
        cart_item.total_price = (new_qty * cart_item.unit_price).quantize(
            Decimal("0.01")
        )
        is_new = False
    else:
        cart_item = Cart(
            user_id=user_id,
            purchase_id=purchase_id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            total_price=total_price,
        )
        session.add(cart_item)
        is_new = True

    await session.commit()
    await session.refresh(cart_item)
    return cart_item, is_new


async def update_cart_quantity(
    session: AsyncSession,
    cart_item_id: int,
    quantity: Decimal,
) -> Cart:
    result = await session.execute(
        select(Cart).where(Cart.id == cart_item_id)
    )
    cart_item = result.scalar_one_or_none()
    if not cart_item:
        raise ValueError("РџРѕР·РёС†РёСЏ РЅРµ РЅР°Р№РґРµРЅР°")

    cart_item.quantity = quantity
    cart_item.total_price = (quantity * cart_item.unit_price).quantize(
        Decimal("0.01")
    )
    await session.commit()
    await session.refresh(cart_item)
    return cart_item


async def remove_from_cart(
    session: AsyncSession, cart_item_id: int
) -> None:
    await session.execute(
        delete(Cart).where(Cart.id == cart_item_id)
    )
    await session.commit()


async def clear_cart(
    session: AsyncSession, user_id: int, purchase_id: int
) -> None:
    await session.execute(
        delete(Cart).where(
            Cart.user_id == user_id, Cart.purchase_id == purchase_id
        )
    )
    await session.commit()


async def get_cart_summary(
    session: AsyncSession, user_id: int, purchase_id: int
) -> Tuple[List[Cart], Decimal]:
    items = await get_cart_items(session, user_id, purchase_id)
    total = sum((item.total_price for item in items), Decimal("0"))
    return items, total

