from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, UserCategory
from app.services.admin_roles import is_manager_or_super
from app.states.admin_states import AssignCategoryStates
from app.services.delivery import get_all_categories, set_user_category

router = Router()


@router.message(F.text == "рџ‘Ґ РЈРїСЂР°РІР»РµРЅРёРµ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏРјРё")
async def user_management(message: Message, user: User):
    if not user.is_admin:
        return

    from app.keyboards.admin import get_delivery_settings_keyboard

    await message.answer(
        "рџ‘Ґ РЈРїСЂР°РІР»РµРЅРёРµ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏРјРё:",
        reply_markup=get_delivery_settings_keyboard(),
    )


@router.message(F.text == "рџљљ РќР°СЃС‚СЂРѕР№РєРё РґРѕСЃС‚Р°РІРєРё")
async def delivery_settings(message: Message, user: User):
    if not user.is_admin:
        return

    from app.keyboards.admin import get_delivery_settings_keyboard

    await message.answer(
        "рџљљ РќР°СЃС‚СЂРѕР№РєРё РґРѕСЃС‚Р°РІРєРё:",
        reply_markup=get_delivery_settings_keyboard(),
    )


@router.callback_query(F.data == "delivery:assign")
async def assign_category_start(
    callback: CallbackQuery, state: FSMContext, user: User
):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    await state.set_state(AssignCategoryStates.waiting_for_user)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ Telegram ID РёР»Рё @username РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ:"
    )
    await callback.answer()


@router.message(AssignCategoryStates.waiting_for_user)
async def assign_category_user(
    message: Message, state: FSMContext, session: AsyncSession
):
    text = message.text.strip()
    query = select(User)

    if text.startswith("@"):
        query = query.where(User.username == text[1:])
    else:
        try:
            telegram_id = int(text)
            query = query.where(User.telegram_id == telegram_id)
        except ValueError:
            await message.answer("РќРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ ID РёР»Рё username")
            return

    result = await session.execute(query)
    target_user = result.scalar_one_or_none()
    if not target_user:
        await message.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ")
        return

    await state.update_data(target_user_id=target_user.id)
    await state.set_state(AssignCategoryStates.waiting_for_category)

    categories = await get_all_categories(session)
    if not categories:
        await message.answer("РќРµС‚ РґРѕСЃС‚СѓРїРЅС‹С… РєР°С‚РµРіРѕСЂРёР№")
        await state.clear()
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=cat.name, callback_data=f"assign:cat:{cat.id}"
        )
    builder.adjust(1)

    await message.answer(
        f"РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ: {target_user.name} (@{target_user.username})\n"
        f"Р’С‹Р±РµСЂРёС‚Рµ РєР°С‚РµРіРѕСЂРёСЋ:",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(
    AssignCategoryStates.waiting_for_category,
    F.data.startswith("assign:cat:"),
)
async def assign_category_finish(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    user: User,
):
    if not user.is_admin or not is_manager_or_super(user):
        return

    category_id = int(callback.data.split(":")[2])

    data = await state.get_data()
    target_user = await session.get(User, data["target_user_id"])

    await set_user_category(session, target_user.id, category_id)

    category = await session.get(UserCategory, category_id)

    await callback.message.edit_text(
        f"вњ… РџРѕР»СЊР·РѕРІР°С‚РµР»СЋ {target_user.name} РЅР°Р·РЅР°С‡РµРЅР° РєР°С‚РµРіРѕСЂРёСЏ В«{category.name}В»."
    )
    await state.clear()
    await callback.answer()

