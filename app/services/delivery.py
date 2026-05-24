from __future__ import annotations

from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import UserCategory, User, TariffType
from app.utils.helpers import max_zero


async def get_user_category(
    session: AsyncSession, user_id: int
) -> Optional[UserCategory]:
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user or not user.category_id:
        return None

    cat_result = await session.execute(
        select(UserCategory).where(UserCategory.id == user.category_id)
    )
    return cat_result.scalar_one_or_none()


async def calculate_delivery(
    category: UserCategory, items_sum: Decimal
) -> Decimal:
    if category.delivery_tariff_type == TariffType.fixed:
        return max_zero(category.delivery_value)
    elif category.delivery_tariff_type == TariffType.percent:
        amount = items_sum * category.delivery_value / Decimal("100")
        return max_zero(amount.quantize(Decimal("0.01")))
    return Decimal("0")


async def set_user_category(
    session: AsyncSession,
    user_id: int,
    category_id: int,
) -> User:
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise ValueError("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ")

    user.category_id = category_id
    await session.commit()
    await session.refresh(user)
    return user


async def get_all_categories(
    session: AsyncSession,
) -> list[UserCategory]:
    result = await session.execute(
        select(UserCategory).where(UserCategory.active == True)
    )
    return list(result.scalars().all())

