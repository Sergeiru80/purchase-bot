from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from aiogram import Bot

from app.database.models import (
    User,
    Purchase,
    PurchaseStatus,
    Cart,
    Order,
    OrderStatus,
)
from app.config import settings
from app.services.purchase import get_current_purchase


async def _send_message(bot: Bot, telegram_id: int, text: str):
    if settings.test_mode:
        tg_id = settings.admin_telegram_id
        text = f"[РўР•РЎРў] {text}"
    else:
        tg_id = telegram_id
    try:
        await bot.send_message(tg_id, text)
    except Exception:
        pass


async def notify_purchase_opened(
    bot: Bot, session: AsyncSession, purchase: Purchase
):
    users = await session.execute(
        select(User).where(
            User.agreement_accepted == True,
            User.is_blocked == False,
        )
    )
    for user in users.scalars().all():
        if settings.subscription_enabled:
            from app.services.subscription import has_active_subscription
            if not await has_active_subscription(session, user.id):
                continue
        text = (
            f"рџ“¦ Р—Р°РєСѓРїРєР° В«{purchase.name}В» РѕС‚РєСЂС‹С‚Р°!\n"
            f"РњРѕР¶РЅРѕ РѕС„РѕСЂРјР»СЏС‚СЊ Р·Р°РєР°Р·С‹.\n\n"
            f"РџРµСЂРµР№С‚Рё РІ РєР°С‚Р°Р»РѕРі: /start"
        )
        await _send_message(bot, user.telegram_id, text)


async def notify_purchase_closing_soon(bot: Bot, session: AsyncSession):
    purchase = await get_current_purchase(session)
    if not purchase or purchase.status != PurchaseStatus.open:
        return

    cart_users = await session.execute(
        select(Cart.user_id)
        .where(
            Cart.purchase_id == purchase.id,
        )
        .distinct()
    )
    for (user_id,) in cart_users.all():
        user = await session.get(User, user_id)
        if user and not user.is_blocked:
            text = (
                f"вЏ° Р—Р°РєСѓРїРєР° В«{purchase.name}В» Р·Р°РєСЂРѕРµС‚СЃСЏ С‡РµСЂРµР· 2 С‡Р°СЃР°.\n"
                f"РЈСЃРїРµР№С‚Рµ РїСЂРѕРІРµСЂРёС‚СЊ СЃРІРѕР№ Р·Р°РєР°Р·!"
            )
            await _send_message(bot, user.telegram_id, text)


async def notify_purchase_closed(bot: Bot, session: AsyncSession, purchase: Purchase):
    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase.id,
            Order.status != OrderStatus.cancelled,
        )
    )
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        if user and not user.is_blocked:
            text = (
                f"рџ”’ РџСЂРёС‘Рј Р·Р°РєР°Р·РѕРІ РѕСЃС‚Р°РЅРѕРІР»РµРЅ.\n"
                f"Р’Р°С€ Р·Р°РєР°Р· Р·Р°С„РёРєСЃРёСЂРѕРІР°РЅ.\n"
                f"РЎСѓРјРјР°: {order.total:.2f} в‚Ѕ\n\n"
                f"РћР¶РёРґР°Р№С‚Рµ СѓРІРµРґРѕРјР»РµРЅРёСЏ Рѕ РіРѕС‚РѕРІРЅРѕСЃС‚Рё Рє РІС‹РґР°С‡Рµ."
            )
            await _send_message(bot, user.telegram_id, text)


async def notify_ready_for_pickup(
    bot: Bot, session: AsyncSession, purchase: Purchase
):
    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase.id,
            Order.status == OrderStatus.paid,
        )
    )
    address = settings.pickup_address
    time_str = settings.pickup_time
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        if user and not user.is_blocked:
            text = (
                f"вњ… Р’Р°С€ Р·Р°РєР°Р· РіРѕС‚РѕРІ Рє РІС‹РґР°С‡Рµ!\n"
                f"РђРґСЂРµСЃ: {address}\n"
                f"Р’СЂРµРјСЏ: {time_str}\n"
                f"РЎСѓРјРјР° Рє РѕРїР»Р°С‚Рµ: {order.total:.2f} в‚Ѕ"
            )
            await _send_message(bot, user.telegram_id, text)


async def notify_order_issued(
    bot: Bot, user: User
):
    text = "рџЋ‰ Р’Р°С€ Р·Р°РєР°Р· РІС‹РґР°РЅ. РЎРїР°СЃРёР±Рѕ Р·Р° СѓС‡Р°СЃС‚РёРµ!"
    await _send_message(bot, user.telegram_id, text)


async def notify_purchase_finished(
    bot: Bot, session: AsyncSession, purchase: Purchase
):
    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase.id,
            Order.status != OrderStatus.cancelled,
        )
    )
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        if user and not user.is_blocked:
            text = (
                f"рџЏЃ Р—Р°РєСѓРїРєР° В«{purchase.name}В» Р·Р°РІРµСЂС€РµРЅР°.\n"
                f"РЎРїР°СЃРёР±Рѕ Р·Р° СѓС‡Р°СЃС‚РёРµ!"
            )
            await _send_message(bot, user.telegram_id, text)

