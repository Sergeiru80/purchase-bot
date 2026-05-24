from __future__ import annotations

from decimal import Decimal
from datetime import datetime
from typing import List, Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Cart,
    Order,
    OrderItem,
    OrderStatus,
    Purchase,
    PurchaseStatus,
    User,
    PromoCode,
    PaymentMethod,
    AuditLog,
    AuditAction,
)
from app.services.delivery import get_user_category, calculate_delivery
from app.services.promo import calculate_promo_discount
from app.services.payment import calculate_payment_surcharge, calculate_total
from app.services.audit import log_audit


async def close_purchase_and_create_orders(
    session: AsyncSession,
    purchase: Purchase,
    performed_by: Optional[int] = None,
) -> List[Order]:
    purchase.status = PurchaseStatus.closed
    purchase.close_date = datetime.utcnow()

    user_ids = await session.execute(
        select(Cart.user_id)
        .where(Cart.purchase_id == purchase.id)
        .distinct()
    )

    orders = []
    for (user_id,) in user_ids.all():
        cart_items = await session.execute(
            select(Cart).where(
                Cart.user_id == user_id, Cart.purchase_id == purchase.id
            )
        )
        items = list(cart_items.scalars().all())
        if not items:
            continue

        user = await session.get(User, user_id)
        items_sum = sum((item.total_price for item in items), Decimal("0"))

        category = await get_user_category(session, user_id)
        delivery_price = (
            await calculate_delivery(category, items_sum)
            if category
            else Decimal("0")
        )

        order = Order(
            purchase_id=purchase.id,
            user_id=user_id,
            items_sum=items_sum,
            items_discount=Decimal("0"),
            delivery_price=delivery_price,
            delivery_discount=Decimal("0"),
            payment_extra=Decimal("0"),
            total=items_sum + delivery_price,
            status=OrderStatus.created,
            created_at=datetime.utcnow(),
        )
        session.add(order)
        await session.flush()

        for cart_item in items:
            product = cart_item.product
            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                total_price=cart_item.total_price,
                product_name=product.name if product else "РўРѕРІР°СЂ",
                unit=product.unit if product else "С€С‚",
            )
            session.add(order_item)

        orders.append(order)

    await session.execute(
        delete(Cart).where(Cart.purchase_id == purchase.id)
    )

    await session.commit()

    await log_audit(
        session,
        "purchases",
        purchase.id,
        AuditAction.update,
        performed_by=performed_by,
        old_values={"status": PurchaseStatus.open.value},
        new_values={"status": PurchaseStatus.closed.value},
    )

    return orders


async def update_order_payment(
    session: AsyncSession,
    order: Order,
    payment_method: PaymentMethod,
    items_discount: Decimal = Decimal("0"),
    delivery_discount: Decimal = Decimal("0"),
    delivery_promo: Optional[PromoCode] = None,
    product_promo: Optional[PromoCode] = None,
) -> Order:
    order.items_discount = items_discount
    order.delivery_discount = delivery_discount
    order.delivery_promo_id = delivery_promo.id if delivery_promo else None
    order.product_promo_id = product_promo.id if product_promo else None
    order.payment_method_id = payment_method.id

    items_net = max(
        Decimal("0"), order.items_sum - order.items_discount
    )
    delivery_net = max(
        Decimal("0"), order.delivery_price - order.delivery_discount
    )

    surcharge = await calculate_payment_surcharge(
        payment_method, items_net, delivery_net
    )
    order.payment_extra = surcharge
    order.total = await calculate_total(
        order.items_sum,
        order.items_discount,
        order.delivery_price,
        order.delivery_discount,
        surcharge,
    )

    await session.commit()
    await session.refresh(order)
    return order

