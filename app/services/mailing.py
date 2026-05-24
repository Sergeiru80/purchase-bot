from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from aiogram import Bot

from app.database.models import (
    User,
    MessageTemplate,
    Order,
    OrderStatus,
    Cart,
    Purchase,
)
from app.config import settings


async def send_mass_mail(
    bot: Bot,
    session: AsyncSession,
    text: str,
    user_ids: list[int],
    test_mode: bool = False,
) -> int:
    sent = 0
    for uid in user_ids:
        user = await session.get(User, uid)
        if not user or user.is_blocked:
            continue
        tg_id = settings.admin_telegram_id if test_mode else user.telegram_id
        try:
            await bot.send_message(tg_id, text)
            sent += 1
        except Exception:
            pass
    return sent


async def get_users_by_purchase(
    session: AsyncSession, purchase_id: int
) -> list[int]:
    order_users = await session.execute(
        select(Order.user_id)
        .where(Order.purchase_id == purchase_id)
        .distinct()
    )
    cart_users = await session.execute(
        select(Cart.user_id)
        .where(Cart.purchase_id == purchase_id)
        .distinct()
    )
    uids = set()
    for (uid,) in order_users.all():
        uids.add(uid)
    for (uid,) in cart_users.all():
        uids.add(uid)
    return list(uids)


async def get_users_by_category(
    session: AsyncSession, category_id: int
) -> list[int]:
    result = await session.execute(
        select(User.id).where(User.category_id == category_id)
    )
    return [row[0] for row in result.all()]


async def get_users_by_order_status(
    session: AsyncSession, purchase_id: int, status: OrderStatus
) -> list[int]:
    result = await session.execute(
        select(Order.user_id).where(
            Order.purchase_id == purchase_id,
            Order.status == status,
        )
    )
    return [row[0] for row in result.all()]


async def render_template(
    template: MessageTemplate, variables: dict
) -> str:
    text = template.body
    for key, val in variables.items():
        text = text.replace(f"{{{key}}}", str(val))
    return text


DEFAULT_TEMPLATES = [
    {
        "name": "Р—Р°РєСЂС‹С‚РёРµ СЃРєРѕСЂРѕ",
        "body": "вЏ° Р—Р°РєСѓРїРєР° В«{purchase_name}В» Р·Р°РєСЂРѕРµС‚СЃСЏ С‡РµСЂРµР· 2 С‡Р°СЃР°. РџСЂРѕРІРµСЂСЊС‚Рµ СЃРІРѕР№ Р·Р°РєР°Р·!",
        "variables": {"purchase_name"},
        "is_system": True,
    },
    {
        "name": "Р“РѕС‚РѕРІРЅРѕСЃС‚СЊ",
        "body": "вњ… Р’Р°С€ Р·Р°РєР°Р· РіРѕС‚РѕРІ Рє РІС‹РґР°С‡Рµ! РђРґСЂРµСЃ: {pickup_address}. Р’СЂРµРјСЏ: {pickup_time}.",
        "variables": {"pickup_address", "pickup_time"},
        "is_system": True,
    },
    {
        "name": "РќРµ Р·Р°Р±СЂР°Р»Рё",
        "body": "вљ пёЏ Р’С‹ РЅРµ Р·Р°Р±СЂР°Р»Рё Р·Р°РєР°Р· РѕС‚ {date}. Р—Р°Р±РµСЂРёС‚Рµ СЃРµРіРѕРґРЅСЏ РґРѕ 20:00, РёРЅР°С‡Рµ Р·Р°РєР°Р· Р±СѓРґРµС‚ Р°РЅРЅСѓР»РёСЂРѕРІР°РЅ.",
        "variables": {"date"},
        "is_system": True,
    },
    {
        "name": "РќРµ РѕРїР»Р°С‚РёР»Рё",
        "body": "рџ’і Р’Р°С€ Р·Р°РєР°Р· РЅР° {total} в‚Ѕ РѕР¶РёРґР°РµС‚ РѕРїР»Р°С‚С‹. РџРµСЂРµРІРµРґРёС‚Рµ РЅР° РєР°СЂС‚Сѓ {card_number} Рё СЃРѕРѕР±С‰РёС‚Рµ Р°РґРјРёРЅСѓ.",
        "variables": {"total", "card_number"},
        "is_system": True,
    },
]

