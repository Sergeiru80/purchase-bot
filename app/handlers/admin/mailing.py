from __future__ import annotations

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, MessageTemplate, Order, OrderStatus
from app.services.mailing import send_mass_mail, get_users_by_purchase, get_users_by_category, get_users_by_order_status, render_template
from app.services.admin_roles import is_manager_or_super
from app.keyboards.admin import get_mailing_keyboard
from app.keyboards.common import get_cancel_keyboard

router = Router()


class MailingStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_confirm = State()


@router.message(F.text == "рџ“ў РњР°СЃСЃРѕРІР°СЏ СЂР°СЃСЃС‹Р»РєР°")
async def mailing_menu(message: Message, user: User):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await message.answer("РЈ РІР°СЃ РЅРµС‚ РїСЂР°РІ РґР»СЏ РјР°СЃСЃРѕРІРѕР№ СЂР°СЃСЃС‹Р»РєРё.")
        return

    await message.answer(
        "рџ“ў РњР°СЃСЃРѕРІР°СЏ СЂР°СЃСЃС‹Р»РєР°\n\n"
        "Р’С‹Р±РµСЂРёС‚Рµ РїРѕР»СѓС‡Р°С‚РµР»РµР№ РёР»Рё РѕС‚РїСЂР°РІСЊС‚Рµ С‚РµРєСЃС‚ РґР»СЏ СЂР°СЃСЃС‹Р»РєРё РІСЃРµРј:",
        reply_markup=get_mailing_keyboard(),
    )


@router.callback_query(F.data.startswith("mailing:send:"))
async def mailing_select_target(callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession):
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.")
        return

    target = callback.data.split(":")[2]
    await state.update_data(target=target)
    await state.set_state(MailingStates.waiting_for_text)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ С‚РµРєСЃС‚ СЂР°СЃСЃС‹Р»РєРё (РјРѕР¶РЅРѕ РёСЃРїРѕР»СЊР·РѕРІР°С‚СЊ РїРµСЂРµРјРµРЅРЅС‹Рµ {name}, {purchase_name}):",
        reply_markup=get_cancel_keyboard(),
    )
    await callback.answer()


@router.message(MailingStates.waiting_for_text)
async def mailing_send_text(message: Message, state: FSMContext, user: User, session: AsyncSession):
    text = message.text.strip()
    data = await state.get_data()
    target = data.get("target", "all")

    await state.update_data(text=text)

    users = []
    if target == "all":
        result = await session.execute(select(User.id))
        users = [r[0] for r in result.all()]
    elif target == "purchase":
        result = await session.execute(select(Order.user_id).distinct())
        users = [r[0] for r in result.all()]

    await state.update_data(user_ids=users)
    await state.set_state(MailingStates.waiting_for_confirm)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="вњ… РћС‚РїСЂР°РІРёС‚СЊ", callback_data="mailing:confirm")
    builder.button(text="вќЊ РћС‚РјРµРЅРёС‚СЊ", callback_data="mailing:cancel")
    builder.adjust(2)

    await message.answer(
        f"рџ“ў РўРµРєСЃС‚ СЂР°СЃСЃС‹Р»РєРё:\n\n{text}\n\n"
        f"РџРѕР»СѓС‡Р°С‚РµР»РµР№: {len(users)}",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(F.data == "mailing:confirm")
async def mailing_confirm(callback: CallbackQuery, state: FSMContext, bot: Bot, session: AsyncSession, user: User):
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.")
        return

    data = await state.get_data()
    text = data.get("text", "")
    user_ids = data.get("user_ids", [])

    if not text or not user_ids:
        await callback.answer("РќРµС‚ РґР°РЅРЅС‹С… РґР»СЏ СЂР°СЃСЃС‹Р»РєРё.")
        await state.clear()
        return

    sent = await send_mass_mail(bot, session, text, user_ids)

    await callback.message.edit_text(
        f"вњ… Р Р°СЃСЃС‹Р»РєР° Р·Р°РІРµСЂС€РµРЅР°.\n"
        f"РћС‚РїСЂР°РІР»РµРЅРѕ: {sent} РёР· {len(user_ids)}"
    )
    await state.clear()
    await callback.answer()

