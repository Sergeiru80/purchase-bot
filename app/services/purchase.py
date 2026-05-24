from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Purchase,
    PurchaseStatus,
    Cart,
    PromoCode,
    AuditLog,
    AuditAction,
)


async def get_current_purchase(session: AsyncSession) -> Optional[Purchase]:
    result = await session.execute(
        select(Purchase).order_by(Purchase.id.desc()).limit(1)
    )
    return result.scalar_one_or_none()


async def create_purchase(
    session: AsyncSession,
    name: Optional[str] = None,
    performed_by: Optional[int] = None,
) -> Purchase:
    current = await get_current_purchase(session)
    if current and current.status in (
        PurchaseStatus.announced,
        PurchaseStatus.open,
        PurchaseStatus.closed,
    ):
        old_status = current.status.value
        current.status = PurchaseStatus.finished
        current.finish_date = datetime.utcnow()

        await log_audit(
            session,
            "purchases",
            current.id,
            AuditAction.update,
            performed_by=performed_by,
            old_values={"status": old_status},
            new_values={"status": PurchaseStatus.finished.value},
        )

        await session.execute(
            delete(Cart).where(Cart.purchase_id == current.id)
        )

        await session.execute(
            update(PromoCode)
            .where(
                PromoCode.purchase_id == current.id,
                PromoCode.active == True,
            )
            .values(active=False)
        )

    purchase = Purchase(
        name=name or f"Р—Р°РєСѓРїРєР° #{datetime.utcnow().strftime('%d.%m.%Y')}",
        status=PurchaseStatus.announced,
        start_date=datetime.utcnow(),
    )
    session.add(purchase)
    await session.commit()
    await session.refresh(purchase)

    await log_audit(
        session,
        "purchases",
        purchase.id,
        AuditAction.insert,
        performed_by=performed_by,
        new_values={"status": PurchaseStatus.announced.value},
    )

    return purchase


async def set_purchase_status(
    session: AsyncSession,
    purchase: Purchase,
    new_status: PurchaseStatus,
    performed_by: Optional[int] = None,
) -> Purchase:
    old_status = purchase.status.value
    purchase.status = new_status

    if new_status == PurchaseStatus.open:
        purchase.start_date = datetime.utcnow()
    elif new_status == PurchaseStatus.closed:
        purchase.close_date = datetime.utcnow()
    elif new_status == PurchaseStatus.finished:
        purchase.finish_date = datetime.utcnow()

    await session.commit()
    await session.refresh(purchase)

    await log_audit(
        session,
        "purchases",
        purchase.id,
        AuditAction.update,
        performed_by=performed_by,
        old_values={"status": old_status},
        new_values={"status": new_status.value},
    )

    return purchase

