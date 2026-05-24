from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Subscription,
    SubscriptionPlan,
    SubscriptionStatus,
    SubscriptionPayment,
    PaymentStatus,
    User,
)
from app.config import settings

SUBSCRIPTION_PRICES = {
    SubscriptionPlan.trial: Decimal("0"),
    SubscriptionPlan.monthly: Decimal("199"),
    SubscriptionPlan.quarterly: Decimal("499"),
    SubscriptionPlan.halfyear: Decimal("899"),
    SubscriptionPlan.yearly: Decimal("1499"),
}

SUBSCRIPTION_DURATION_DAYS = {
    SubscriptionPlan.trial: 7,
    SubscriptionPlan.monthly: 30,
    SubscriptionPlan.quarterly: 90,
    SubscriptionPlan.halfyear: 180,
    SubscriptionPlan.yearly: 365,
}

SUBSCRIPTION_LABELS = {
    SubscriptionPlan.trial: "РџСЂРѕР±РЅС‹Р№ (7 РґРЅРµР№)",
    SubscriptionPlan.monthly: "РњРµСЃСЏС‡РЅС‹Р№",
    SubscriptionPlan.quarterly: "РљРІР°СЂС‚Р°Р»СЊРЅС‹Р№",
    SubscriptionPlan.halfyear: "РџРѕР»СѓРіРѕРґРѕРІРѕР№",
    SubscriptionPlan.yearly: "Р“РѕРґРѕРІРѕР№",
}


async def has_active_subscription(
    session: AsyncSession, user_id: int
) -> bool:
    if not settings.subscription_enabled:
        return True
    result = await session.execute(
        select(Subscription).where(
            and_(
                Subscription.user_id == user_id,
                Subscription.status == SubscriptionStatus.active,
                Subscription.end_date > datetime.utcnow(),
            )
        )
    )
    return result.scalar_one_or_none() is not None


async def create_trial_subscription(
    session: AsyncSession, user_id: int
) -> Subscription:
    existing = await session.execute(
        select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.plan_type == SubscriptionPlan.trial,
        )
    )
    if existing.scalar_one_or_none():
        return None

    sub = Subscription(
        user_id=user_id,
        plan_type=SubscriptionPlan.trial,
        price=SUBSCRIPTION_PRICES[SubscriptionPlan.trial],
        start_date=datetime.utcnow(),
        end_date=datetime.utcnow()
        + timedelta(days=SUBSCRIPTION_DURATION_DAYS[SubscriptionPlan.trial]),
        status=SubscriptionStatus.active,
    )
    session.add(sub)
    await session.commit()
    await session.refresh(sub)
    return sub


async def create_subscription(
    session: AsyncSession,
    user_id: int,
    plan: SubscriptionPlan,
) -> Subscription:
    sub = Subscription(
        user_id=user_id,
        plan_type=plan,
        price=SUBSCRIPTION_PRICES[plan],
        start_date=datetime.utcnow(),
        end_date=datetime.utcnow()
        + timedelta(days=SUBSCRIPTION_DURATION_DAYS[plan]),
        status=SubscriptionStatus.active,
    )
    session.add(sub)
    await session.commit()
    await session.refresh(sub)
    return sub


async def create_pending_payment(
    session: AsyncSession,
    user_id: int,
    plan: SubscriptionPlan,
    proof_file_id: Optional[str] = None,
) -> tuple[Subscription, SubscriptionPayment]:
    sub = await create_subscription(session, user_id, plan)

    payment = SubscriptionPayment(
        subscription_id=sub.id,
        user_id=user_id,
        amount=SUBSCRIPTION_PRICES[plan],
        status=PaymentStatus.pending,
        proof_file_id=proof_file_id,
    )
    session.add(payment)
    sub.status = SubscriptionStatus.active
    await session.commit()
    await session.refresh(payment)
    return sub, payment


async def confirm_payment(
    session: AsyncSession,
    payment_id: int,
    admin_id: int,
) -> SubscriptionPayment:
    result = await session.execute(
        select(SubscriptionPayment).where(
            SubscriptionPayment.id == payment_id,
            SubscriptionPayment.status == PaymentStatus.pending,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise ValueError("РџР»Р°С‚С‘Р¶ РЅРµ РЅР°Р№РґРµРЅ РёР»Рё СѓР¶Рµ РѕР±СЂР°Р±РѕС‚Р°РЅ")

    payment.status = PaymentStatus.confirmed
    payment.confirmed_by = admin_id
    payment.confirmed_at = datetime.utcnow()

    sub = await session.get(Subscription, payment.subscription_id)
    if sub:
        sub.status = SubscriptionStatus.active

    await session.commit()
    return payment


async def reject_payment(
    session: AsyncSession,
    payment_id: int,
    admin_id: int,
    comment: str,
) -> SubscriptionPayment:
    result = await session.execute(
        select(SubscriptionPayment).where(
            SubscriptionPayment.id == payment_id,
            SubscriptionPayment.status == PaymentStatus.pending,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise ValueError("РџР»Р°С‚С‘Р¶ РЅРµ РЅР°Р№РґРµРЅ РёР»Рё СѓР¶Рµ РѕР±СЂР°Р±РѕС‚Р°РЅ")

    payment.status = PaymentStatus.rejected
    payment.confirmed_by = admin_id
    payment.admin_comment = comment
    payment.confirmed_at = datetime.utcnow()

    sub = await session.get(Subscription, payment.subscription_id)
    if sub:
        sub.status = SubscriptionStatus.cancelled

    await session.commit()
    return payment


async def suspend_subscription(
    session: AsyncSession, user_id: int, days: int
):
    result = await session.execute(
        select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.status == SubscriptionStatus.active,
        )
    )
    sub = result.scalar_one_or_none()
    if sub:
        sub.status = SubscriptionStatus.suspended
        if sub.end_date:
            sub.end_date = sub.end_date + timedelta(days=days)
        await session.commit()


async def resume_subscription(
    session: AsyncSession, user_id: int, extra_days: int = 0
):
    result = await session.execute(
        select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.status == SubscriptionStatus.suspended,
        )
    )
    sub = result.scalar_one_or_none()
    if sub:
        sub.status = SubscriptionStatus.active
        if extra_days and sub.end_date:
            sub.end_date = sub.end_date + timedelta(days=extra_days)
        await session.commit()

