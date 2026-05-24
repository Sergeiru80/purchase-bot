from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import PaymentMethod, AppliesTo, SurchargeType, User
from app.utils.helpers import max_zero


async def get_active_payment_methods(
    session: AsyncSession,
) -> List[PaymentMethod]:
    result = await session.execute(
        select(PaymentMethod).where(PaymentMethod.active == True)
    )
    return list(result.scalars().all())


async def calculate_payment_surcharge(
    method: PaymentMethod,
    items_net: Decimal,
    delivery_net: Decimal,
) -> Decimal:
    if method.applies_to == AppliesTo.items:
        base = items_net
    elif method.applies_to == AppliesTo.delivery:
        base = delivery_net
    else:
        base = items_net + delivery_net

    if method.min_order_sum and base < method.min_order_sum:
        return Decimal("0")

    if method.surcharge_type == SurchargeType.percent:
        extra = base * method.surcharge_value / Decimal("100")
    else:
        extra = method.surcharge_value

    if method.max_surcharge:
        extra = min(extra, method.max_surcharge)

    return max_zero(extra.quantize(Decimal("0.01")))


async def calculate_total(
    items_sum: Decimal,
    items_discount: Decimal,
    delivery_price: Decimal,
    delivery_discount: Decimal,
    surcharge: Decimal,
) -> Decimal:
    items_net = max_zero(items_sum - items_discount)
    delivery_net = max_zero(delivery_price - delivery_discount)
    total = items_net + delivery_net + surcharge
    return max_zero(total.quantize(Decimal("0.01")))

