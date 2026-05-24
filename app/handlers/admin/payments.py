from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import PaymentMethod, SurchargeType, AppliesTo, User
from app.services.admin_roles import is_manager_or_super
from app.states.admin_states import PaymentMethodStates
from app.utils.helpers import parse_decimal

router = Router()


@router.message(F.text == "рџ’і РЎРїРѕСЃРѕР±С‹ РѕРїР»Р°С‚С‹")
async def payment_management(message: Message, user: User, session: AsyncSession):
    if not user.is_admin:
        return

    methods = await session.execute(
        select(PaymentMethod).where(PaymentMethod.active == True)
    )
    methods_list = methods.scalars().all()

    lines = ["рџ’і РЎРїРѕСЃРѕР±С‹ РѕРїР»Р°С‚С‹:\n"]
    for m in methods_list:
        extra_type = "%" if m.surcharge_type == SurchargeType.percent else "в‚Ѕ"
        lines.append(
            f"- {m.name}: +{m.surcharge_value}{extra_type} (РЅР° {m.applies_to.value})"
        )

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="вћ• Р”РѕР±Р°РІРёС‚СЊ СЃРїРѕСЃРѕР±", callback_data="payment:add")
    builder.adjust(1)

    await message.answer(
        "\n".join(lines), reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "payment:add")
async def add_payment_start(
    callback: CallbackQuery, state: FSMContext, user: User
):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    await state.set_state(PaymentMethodStates.waiting_for_name)
    await callback.message.edit_text("Р’РІРµРґРёС‚Рµ РЅР°Р·РІР°РЅРёРµ СЃРїРѕСЃРѕР±Р° РѕРїР»Р°С‚С‹:")
    await callback.answer()


@router.message(PaymentMethodStates.waiting_for_name)
async def add_payment_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(PaymentMethodStates.waiting_for_surcharge_type)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="РџСЂРѕС†РµРЅС‚ (%)", callback_data="pmt:type:percent")
    builder.button(text="Р¤РёРєСЃРёСЂРѕРІР°РЅРЅР°СЏ (в‚Ѕ)", callback_data="pmt:type:fixed")
    builder.adjust(2)

    await message.answer(
        "РўРёРї РЅР°РґР±Р°РІРєРё:", reply_markup=builder.as_markup()
    )


@router.callback_query(
    PaymentMethodStates.waiting_for_surcharge_type,
    F.data.startswith("pmt:type:"),
)
async def add_payment_type(callback: CallbackQuery, state: FSMContext):
    stype = callback.data.split(":")[2]
    await state.update_data(
        surcharge_type=SurchargeType.percent if stype == "percent" else SurchargeType.fixed
    )
    await state.set_state(PaymentMethodStates.waiting_for_value)
    await callback.message.edit_text("Р’РІРµРґРёС‚Рµ Р·РЅР°С‡РµРЅРёРµ РЅР°РґР±Р°РІРєРё:")
    await callback.answer()


@router.message(PaymentMethodStates.waiting_for_value)
async def add_payment_value(message: Message, state: FSMContext):
    val = parse_decimal(message.text)
    if val is None or val < 0:
        await message.answer("Р’РІРµРґРёС‚Рµ РєРѕСЂСЂРµРєС‚РЅРѕРµ С‡РёСЃР»Рѕ.")
        return
    await state.update_data(surcharge_value=val)
    await state.set_state(PaymentMethodStates.waiting_for_applies_to)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="РќР° С‚РѕРІР°СЂС‹", callback_data="pmt:applies:items")
    builder.button(text="РќР° РґРѕСЃС‚Р°РІРєСѓ", callback_data="pmt:applies:delivery")
    builder.button(text="РќР° РёС‚РѕРі", callback_data="pmt:applies:total")
    builder.adjust(2)

    await message.answer(
        "РќР° С‡С‚Рѕ РїСЂРёРјРµРЅСЏРµС‚СЃСЏ РЅР°РґР±Р°РІРєР°:", reply_markup=builder.as_markup()
    )


@router.callback_query(
    PaymentMethodStates.waiting_for_applies_to,
    F.data.startswith("pmt:applies:"),
)
async def add_payment_applies(callback: CallbackQuery, state: FSMContext):
    applies = callback.data.split(":")[2]
    applies_map = {
        "items": AppliesTo.items,
        "delivery": AppliesTo.delivery,
        "total": AppliesTo.total,
    }
    await state.update_data(applies_to=applies_map[applies])
    await state.set_state(PaymentMethodStates.waiting_for_min_sum)
    await callback.message.edit_text(
        "РњРёРЅРёРјР°Р»СЊРЅР°СЏ СЃСѓРјРјР° Р·Р°РєР°Р·Р° (0 вЂ” Р±РµР· РѕРіСЂР°РЅРёС‡РµРЅРёСЏ):"
    )
    await callback.answer()


@router.message(PaymentMethodStates.waiting_for_min_sum)
async def add_payment_min_sum(message: Message, state: FSMContext):
    val = parse_decimal(message.text)
    if val is None:
        await message.answer("Р’РІРµРґРёС‚Рµ С‡РёСЃР»Рѕ.")
        return
    await state.update_data(min_order_sum=val if val > 0 else None)
    await state.set_state(PaymentMethodStates.waiting_for_max_surcharge)
    await message.answer(
        "РњР°РєСЃРёРјР°Р»СЊРЅР°СЏ РЅР°РґР±Р°РІРєР° (0 вЂ” Р±РµР· РѕРіСЂР°РЅРёС‡РµРЅРёСЏ):"
    )


@router.message(PaymentMethodStates.waiting_for_max_surcharge)
async def add_payment_finish(
    message: Message, state: FSMContext, session: AsyncSession, user: User
):
    if not user.is_admin or not is_manager_or_super(user):
        return

    val = parse_decimal(message.text)
    if val is None:
        await message.answer("Р’РІРµРґРёС‚Рµ С‡РёСЃР»Рѕ.")
        return

    data = await state.get_data()
    method = PaymentMethod(
        name=data["name"],
        surcharge_type=data["surcharge_type"],
        surcharge_value=data["surcharge_value"],
        applies_to=data["applies_to"],
        min_order_sum=data.get("min_order_sum"),
        max_surcharge=val if val > 0 else None,
        active=True,
    )
    session.add(method)
    await session.commit()

    await message.answer(f"вњ… РЎРїРѕСЃРѕР± РѕРїР»Р°С‚С‹ В«{method.name}В» РґРѕР±Р°РІР»РµРЅ.")
    await state.clear()

