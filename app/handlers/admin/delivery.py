from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import UserCategory, TariffType, User
from app.services.delivery import get_all_categories
from app.services.admin_roles import is_manager_or_super
from app.states.admin_states import DeliveryCategoryStates

router = Router()


@router.callback_query(F.data == "delivery:categories")
async def delivery_categories_list(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin:
        return

    categories = await get_all_categories(session)
    lines = ["рџ“Љ РљР°С‚РµРіРѕСЂРёРё РіСЂР°Р¶РґР°РЅ:\n"]
    for cat in categories:
        tariff = "С„РёРєСЃ" if cat.delivery_tariff_type == TariffType.fixed else "%"
        lines.append(
            f"- {cat.name}: {cat.delivery_value} ({tariff})"
        )

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="вћ• Р”РѕР±Р°РІРёС‚СЊ РєР°С‚РµРіРѕСЂРёСЋ", callback_data="delivery:add_cat")
    builder.adjust(1)

    await callback.message.edit_text(
        "\n".join(lines), reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "delivery:add_cat")
async def add_category_start(
    callback: CallbackQuery, state: FSMContext, user: User
):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    await state.set_state(DeliveryCategoryStates.waiting_for_name)
    await callback.message.edit_text("Р’РІРµРґРёС‚Рµ РЅР°Р·РІР°РЅРёРµ РєР°С‚РµРіРѕСЂРёРё:")
    await callback.answer()


@router.message(DeliveryCategoryStates.waiting_for_name)
async def add_category_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(DeliveryCategoryStates.waiting_for_tariff_type)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="Р¤РёРєСЃРёСЂРѕРІР°РЅРЅР°СЏ", callback_data="delivery:tariff:fixed")
    builder.button(text="РџСЂРѕС†РµРЅС‚", callback_data="delivery:tariff:percent")
    builder.adjust(2)

    await message.answer("Р’С‹Р±РµСЂРёС‚Рµ С‚РёРї С‚Р°СЂРёС„Р°:", reply_markup=builder.as_markup())


@router.callback_query(
    DeliveryCategoryStates.waiting_for_tariff_type,
    F.data.startswith("delivery:tariff:"),
)
async def add_category_tariff_type(
    callback: CallbackQuery, state: FSMContext
):
    tariff_type = callback.data.split(":")[2]
    await state.update_data(
        tariff_type=TariffType.fixed if tariff_type == "fixed" else TariffType.percent
    )
    await state.set_state(DeliveryCategoryStates.waiting_for_value)
    await callback.message.edit_text("Р’РІРµРґРёС‚Рµ Р·РЅР°С‡РµРЅРёРµ С‚Р°СЂРёС„Р°:")
    await callback.answer()


@router.message(DeliveryCategoryStates.waiting_for_value)
async def add_category_value(
    message: Message, state: FSMContext, session: AsyncSession, user: User
):
    if not user.is_admin or not is_manager_or_super(user):
        return

    from app.utils.helpers import parse_decimal

    value = parse_decimal(message.text)
    if value is None or value < 0:
        await message.answer("Р’РІРµРґРёС‚Рµ РєРѕСЂСЂРµРєС‚РЅРѕРµ РїРѕР»РѕР¶РёС‚РµР»СЊРЅРѕРµ С‡РёСЃР»Рѕ.")
        return

    data = await state.get_data()
    cat = UserCategory(
        name=data["name"],
        delivery_tariff_type=data["tariff_type"],
        delivery_value=value,
    )
    session.add(cat)
    await session.commit()

    await message.answer(f"вњ… РљР°С‚РµРіРѕСЂРёСЏ В«{cat.name}В» РґРѕР±Р°РІР»РµРЅР°.")
    await state.clear()

