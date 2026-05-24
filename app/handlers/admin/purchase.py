from __future__ import annotations

from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Purchase, PurchaseStatus, User
from app.keyboards.admin import (
    get_admin_keyboard,
    get_purchase_management_keyboard,
)
from app.keyboards.common import get_main_keyboard
from app.services.purchase import (
    create_purchase,
    set_purchase_status,
    get_current_purchase,
)
from app.services.order import close_purchase_and_create_orders
from app.services.admin_roles import is_manager_or_super
from app.services.notification import (
    notify_purchase_opened,
    notify_purchase_closed,
    notify_purchase_closing_soon,
    notify_purchase_finished,
)
from app.services.reports import generate_product_report, generate_user_report

router = Router()


def admin_filter():
    return F.from_user.id.in_(...)  # will be set dynamically


@router.message(F.text == "вљ™ РђРґРјРёРЅ-РїР°РЅРµР»СЊ")
async def admin_panel(message: Message, user: User):
    if not user.is_admin:
        await message.answer("РЈ РІР°СЃ РЅРµС‚ РґРѕСЃС‚СѓРїР° Рє Р°РґРјРёРЅ-РїР°РЅРµР»Рё.")
        return

    role = user.admin_role.value if user.admin_role else "manager"
    await message.answer(
        f"вљ™ РђРґРјРёРЅ-РїР°РЅРµР»СЊ (СЂРѕР»СЊ: {role})",
        reply_markup=get_admin_keyboard(role).as_markup(resize_keyboard=True),
    )


@router.message(F.text == "рџ†• РЎРѕР·РґР°С‚СЊ РЅРѕРІСѓСЋ Р·Р°РєСѓРїРєСѓ")
async def create_new_purchase(message: Message, user: User, session: AsyncSession):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await message.answer("РЈ РІР°СЃ РЅРµС‚ РїСЂР°РІ РґР»СЏ СЃРѕР·РґР°РЅРёСЏ Р·Р°РєСѓРїРѕРє.")
        return

    purchase = await create_purchase(session, performed_by=user.id)
    role = user.admin_role.value if user.admin_role else "manager"
    await message.answer(
        f"вњ… РЎРѕР·РґР°РЅР° РЅРѕРІР°СЏ Р·Р°РєСѓРїРєР°: {purchase.name}\n"
        f"РЎС‚Р°С‚СѓСЃ: РћР±СЉСЏРІР»РµРЅР°\n\n"
        f"РўРµРїРµСЂСЊ РІС‹ РјРѕР¶РµС‚Рµ РґРѕР±Р°РІРёС‚СЊ С‚РѕРІР°СЂС‹.",
        reply_markup=get_admin_keyboard(role).as_markup(resize_keyboard=True),
    )


@router.message(F.text == "рџљЄ РЈРїСЂР°РІР»РµРЅРёРµ Р·Р°РєСѓРїРєРѕР№")
async def manage_purchase(message: Message, user: User, session: AsyncSession):
    if not user.is_admin:
        return

    purchase = await get_current_purchase(session)
    if not purchase:
        await message.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё. РЎРѕР·РґР°Р№С‚Рµ РЅРѕРІСѓСЋ.")
        return

    status_names = {
        PurchaseStatus.inactive: "РќРµ Р°РєС‚РёРІРЅР°",
        PurchaseStatus.announced: "РћР±СЉСЏРІР»РµРЅР°",
        PurchaseStatus.open: "РћС‚РєСЂС‹С‚Р°",
        PurchaseStatus.closed: "Р—Р°РєСЂС‹С‚Р°",
        PurchaseStatus.finished: "Р—Р°РІРµСЂС€РµРЅР°",
    }

    await message.answer(
        f"РўРµРєСѓС‰Р°СЏ Р·Р°РєСѓРїРєР°: {purchase.name}\n"
        f"РЎС‚Р°С‚СѓСЃ: {status_names.get(purchase.status, purchase.status.value)}\n\n"
        f"Р’С‹Р±РµСЂРёС‚Рµ РґРµР№СЃС‚РІРёРµ:",
        reply_markup=get_purchase_management_keyboard(purchase.status.value),
    )


@router.callback_query(F.data.startswith("purchase:"))
async def purchase_action(callback: CallbackQuery, user: User, session: AsyncSession):
    if not user.is_admin or not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°")
        return

    action = callback.data.split(":")[1]
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё")
        return

    try:
        if action == "announce":
            purchase = await set_purchase_status(
                session, purchase, PurchaseStatus.announced, performed_by=user.id
            )
            await callback.message.edit_text("вњ… Р—Р°РєСѓРїРєР° РїРµСЂРµРІРµРґРµРЅР° РІ СЃС‚Р°С‚СѓСЃ В«РћР±СЉСЏРІР»РµРЅР°В»")
        elif action == "open":
            purchase = await set_purchase_status(
                session, purchase, PurchaseStatus.open, performed_by=user.id
            )
            await callback.message.edit_text("вњ… Р—Р°РєСѓРїРєР° РѕС‚РєСЂС‹С‚Р° РґР»СЏ Р·Р°РєР°Р·РѕРІ")
            await notify_purchase_opened(callback.bot, session, purchase)
        elif action == "close":
            await close_purchase_and_create_orders(session, purchase, performed_by=user.id)
            await callback.message.edit_text(
                "вњ… Р—Р°РєСѓРїРєР° Р·Р°РєСЂС‹С‚Р°. Р—Р°РєР°Р·С‹ СЃС„РѕСЂРјРёСЂРѕРІР°РЅС‹."
            )
            await notify_purchase_closed(callback.bot, session, purchase)

            product_report = await generate_product_report(session, purchase.id)
            user_report = await generate_user_report(session, purchase.id)

            admins = await session.execute(
                select(User).where(User.is_admin == True)
            )
            for admin in admins.scalars().all():
                try:
                    await callback.bot.send_message(
                        admin.telegram_id,
                        f"рџ“¦ РЎРІРѕРґРєР° РїРѕ С‚РѕРІР°СЂР°Рј:\n\n{product_report[:3000]}"
                    )
                    await callback.bot.send_message(
                        admin.telegram_id,
                        f"рџ‘¤ РћС‚С‡С‘С‚ РїРѕ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏРј:\n\n{user_report[:3000]}"
                    )
                except Exception:
                    pass
        elif action == "finish":
            purchase = await set_purchase_status(
                session, purchase, PurchaseStatus.finished, performed_by=user.id
            )
            await callback.message.edit_text("вњ… Р—Р°РєСѓРїРєР° Р·Р°РІРµСЂС€РµРЅР°")
            await notify_purchase_finished(callback.bot, session, purchase)
    except Exception as e:
        await callback.message.edit_text(f"вќЊ РћС€РёР±РєР°: {e}")

    await callback.answer()

