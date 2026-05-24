from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    PromoCode,
    PromoCodeCategory,
    PromoUsage,
    PromoAppliesTo,
    PromoType,
    User,
    UserCategory,
    Cart,
    Product,
)
from app.utils.helpers import max_zero


async def get_active_promo(
    session: AsyncSession, code: str
) -> Optional[PromoCode]:
    result = await session.execute(
        select(PromoCode).where(
            and_(
                PromoCode.code == code.upper(),
                PromoCode.active == True,
            )
        )
    )
    return result.scalar_one_or_none()


async def validate_promo(
    session: AsyncSession,
    promo: PromoCode,
    user: User,
    items_sum: Decimal,
) -> Tuple[bool, str]:
    now = datetime.utcnow()

    if promo.start_date and now < promo.start_date:
        return False, "РџСЂРѕРјРѕРєРѕРґ РµС‰С‘ РЅРµ Р°РєС‚РёРІРµРЅ"
    if promo.end_date and now > promo.end_date:
        return False, "РЎСЂРѕРє РґРµР№СЃС‚РІРёСЏ РїСЂРѕРјРѕРєРѕРґР° РёСЃС‚С‘Рє"

    if promo.usage_type == "total_limit" and promo.usage_limit:
        if promo.used_count >= promo.usage_limit:
            return False, "Р›РёРјРёС‚ РёСЃРїРѕР»СЊР·РѕРІР°РЅРёР№ РїСЂРѕРјРѕРєРѕРґР° РёСЃС‡РµСЂРїР°РЅ"

    if promo.min_order_sum and items_sum < promo.min_order_sum:
        return (
            False,
            f"РњРёРЅРёРјР°Р»СЊРЅР°СЏ СЃСѓРјРјР° Р·Р°РєР°Р·Р°: {promo.min_order_sum:.2f} в‚Ѕ",
        )

    if promo.usage_type == "once_per_user":
        usage_result = await session.execute(
            select(PromoUsage).where(
                and_(
                    PromoUsage.promo_id == promo.id,
                    PromoUsage.user_id == user.id,
                )
            )
        )
        if usage_result.scalar_one_or_none():
            return False, "Р’С‹ СѓР¶Рµ РёСЃРїРѕР»СЊР·РѕРІР°Р»Рё СЌС‚РѕС‚ РїСЂРѕРјРѕРєРѕРґ"

    if promo.user_categories:
        cat_ids = [pc.user_category_id for pc in promo.user_categories]
        if user.category_id and user.category_id not in cat_ids:
            return False, "РџСЂРѕРјРѕРєРѕРґ РЅРµРґРѕСЃС‚СѓРїРµРЅ РґР»СЏ РІР°С€РµР№ РєР°С‚РµРіРѕСЂРёРё"

    return True, "OK"


async def calculate_promo_discount(
    session: AsyncSession,
    promo: PromoCode,
    items_sum: Decimal,
    delivery_price: Decimal,
    cart_items: List[Cart],
) -> Decimal:
    if promo.applies_to == PromoAppliesTo.delivery:
        base = delivery_price
    elif promo.applies_to == PromoAppliesTo.product and promo.product_id:
        product_ids = {promo.product_id}
        relevant_sum = sum(
            item.total_price
            for item in cart_items
            if item.product_id in product_ids
        )
        base = Decimal(str(relevant_sum))
    elif promo.applies_to == PromoAppliesTo.category and promo.category_id:
        product_result = await session.execute(
            select(Product.id).where(
                Product.category_id == promo.category_id
            )
        )
        cat_product_ids = {row[0] for row in product_result.all()}
        relevant_sum = sum(
            item.total_price
            for item in cart_items
            if item.product_id in cat_product_ids
        )
        base = Decimal(str(relevant_sum))
    else:
        base = items_sum

    if promo.type == PromoType.fixed:
        discount = promo.value
    else:
        discount = base * promo.value / Decimal("100")

    if promo.max_discount:
        discount = min(discount, promo.max_discount)

    return max_zero(discount.quantize(Decimal("0.01")))


async def apply_promo(
    session: AsyncSession,
    promo: PromoCode,
    user_id: int,
    order_id: Optional[int],
    discount_amount: Decimal,
) -> PromoUsage:
    usage = PromoUsage(
        promo_id=promo.id,
        user_id=user_id,
        order_id=order_id,
        discount_amount=discount_amount,
    )
    promo.used_count = (promo.used_count or 0) + 1
    session.add(usage)
    await session.commit()
    return usage

