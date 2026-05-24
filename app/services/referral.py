from __future__ import annotations

from decimal import Decimal
from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    User,
    Referral,
    ReferralStatus,
    BonusType,
    UserBalance,
    Order,
    OrderStatus,
)
from app.config import settings


async def create_referral_link(user: User) -> str:
    return f"https://t.me/{(await _get_bot_username())}?start={user.referral_code}"


async def _get_bot_username() -> str:
    return "purchase_bot"


async def process_referral(
    session: AsyncSession, invited_user: User, referral_code: str
) -> Optional[User]:
    if not referral_code.startswith("ref"):
        return None

    result = await session.execute(
        select(User).where(User.referral_code == referral_code)
    )
    inviter = result.scalar_one_or_none()
    if not inviter or inviter.id == invited_user.id:
        return None

    ref_count = await session.execute(
        select(func.count(Referral.id)).where(
            Referral.inviter_user_id == inviter.id,
            Referral.status != ReferralStatus.registered,
        )
    )
    if ref_count.scalar() >= settings.referral_max_count:
        return None

    invited_user.referred_by = inviter.id

    referral = Referral(
        inviter_user_id=inviter.id,
        invited_user_id=invited_user.id,
        status=ReferralStatus.registered,
    )
    session.add(referral)
    await session.commit()
    return inviter


async def check_first_order(
    session: AsyncSession, user_id: int
) -> None:
    result = await session.execute(
        select(Referral).where(Referral.invited_user_id == user_id)
    )
    referral = result.scalar_one_or_none()
    if not referral or referral.status != ReferralStatus.registered:
        return

    order_result = await session.execute(
        select(Order).where(
            Order.user_id == user_id,
            Order.status.in_([OrderStatus.issued, OrderStatus.paid]),
        )
    )
    first_order = order_result.scalar_one_or_none()
    if not first_order:
        return

    bonus_type = BonusType.promo
    bonus_value = f"{settings.referral_bonus_value}"

    referral.status = ReferralStatus.first_order
    referral.bonus_type = bonus_type
    referral.bonus_value = bonus_value

    balance = await session.execute(
        select(UserBalance).where(
            UserBalance.user_id == referral.inviter_user_id
        )
    )
    user_balance = balance.scalar_one_or_none()
    if not user_balance:
        user_balance = UserBalance(
            user_id=referral.inviter_user_id,
            points_balance=Decimal(str(settings.referral_bonus_value)),
        )
        session.add(user_balance)
    else:
        user_balance.points_balance += Decimal(
            str(settings.referral_bonus_value)
        )

    referral.status = ReferralStatus.bonus_given
    await session.commit()


async def get_referral_stats(
    session: AsyncSession, user_id: int
) -> dict:
    total = await session.execute(
        select(func.count(Referral.id)).where(
            Referral.inviter_user_id == user_id
        )
    )
    active = await session.execute(
        select(func.count(Referral.id)).where(
            Referral.inviter_user_id == user_id,
            Referral.status == ReferralStatus.bonus_given,
        )
    )
    pending = await session.execute(
        select(func.count(Referral.id)).where(
            Referral.inviter_user_id == user_id,
            Referral.status == ReferralStatus.first_order,
        )
    )

    referrals = await session.execute(
        select(Referral).where(Referral.inviter_user_id == user_id)
    )

    return {
        "total": total.scalar() or 0,
        "active": active.scalar() or 0,
        "pending": pending.scalar() or 0,
        "referrals": list(referrals.scalars().all()),
    }

