from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, PickupPoint, DeliveryType
from app.keyboards.user import get_main_user_keyboard
from app.services.subscription import create_trial_subscription
from app.config import settings

router = Router()


class RegistrationStates(StatesGroup):
    waiting_for_agreement = State()
    waiting_for_delivery_type = State()
    waiting_for_pickup_point = State()
    waiting_for_address = State()
    waiting_for_phone = State()
    waiting_for_confirm = State()


async def check_registration(user: User) -> bool:
    return (
        user.agreement_accepted
        and user.phone is not None
        and user.address is not None
    )


@router.callback_query(F.data == "reg:start")
@router.message(F.text == "рџ“ќ Р—Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°С‚СЊСЃСЏ")
async def start_registration(event, state: FSMContext, user: User):
    if await check_registration(user):
        if hasattr(event, "message"):
            await event.message.answer(
                "вњ… Р’С‹ СѓР¶Рµ Р·Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°РЅС‹. РњРѕР¶РµС‚Рµ РѕС„РѕСЂРјР»СЏС‚СЊ Р·Р°РєР°Р·С‹."
            )
        else:
            await event.answer("Р’С‹ СѓР¶Рµ Р·Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°РЅС‹.")
        return

    await state.set_state(RegistrationStates.waiting_for_agreement)

    text = (
        "РџР•Р Р•Р” РќРђР§РђР›РћРњ Р РђР‘РћРўР«\n\n"
        "Р‘РѕС‚ РјРѕР¶РµС‚ Р·Р°РїСЂР°С€РёРІР°С‚СЊ РІР°С€Рё РїРµСЂСЃРѕРЅР°Р»СЊРЅС‹Рµ РґР°РЅРЅС‹Рµ: РёРјСЏ, С‚РµР»РµС„РѕРЅ, "
        "Р°РґСЂРµСЃ РґРѕСЃС‚Р°РІРєРё Рё РґСЂСѓРіРёРµ РґР°РЅРЅС‹Рµ, РЅРµРѕР±С…РѕРґРёРјС‹Рµ РґР»СЏ РІС‹РїРѕР»РЅРµРЅРёСЏ Р·Р°РєР°Р·Р°.\n\n"
        "РќР°Р¶РёРјР°СЏ РєРЅРѕРїРєСѓ РЅРёР¶Рµ, РІС‹ РїРѕРґС‚РІРµСЂР¶РґР°РµС‚Рµ СЃРѕРіР»Р°СЃРёРµ СЃ:\n"
        "вЂ” РџРѕР»РёС‚РёРєРѕР№ РєРѕРЅС„РёРґРµРЅС†РёР°Р»СЊРЅРѕСЃС‚Рё\n"
        "вЂ” РџРѕР»СЊР·РѕРІР°С‚РµР»СЊСЃРєРёРј СЃРѕРіР»Р°С€РµРЅРёРµРј"
    )

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“„ РџРѕР»РёС‚РёРєР° РєРѕРЅС„РёРґРµРЅС†РёР°Р»СЊРЅРѕСЃС‚Рё", callback_data="docs:policy")
    builder.button(text="рџ“„ РџРѕР»СЊР·РѕРІР°С‚РµР»СЊСЃРєРѕРµ СЃРѕРіР»Р°С€РµРЅРёРµ", callback_data="docs:terms")
    builder.button(text="вњ… РџСЂРёРЅСЏС‚СЊ Рё РЅР°С‡Р°С‚СЊ", callback_data="reg:agree")
    builder.adjust(1)

    if isinstance(event, Message):
        await event.answer(text, reply_markup=builder.as_markup())
    else:
        await event.message.edit_text(text, reply_markup=builder.as_markup())
        await event.answer()


@router.callback_query(F.data == "docs:policy")
async def show_policy(callback: CallbackQuery):
    text = (
        "РџРћР›РРўРРљРђ РљРћРќР¤РР”Р•РќР¦РРђР›Р¬РќРћРЎРўР\n\n"
        "1. РљР°РєРёРµ РґР°РЅРЅС‹Рµ СЃРѕР±РёСЂР°СЋС‚СЃСЏ\n"
        "Р‘РѕС‚ РјРѕР¶РµС‚ РїРѕР»СѓС‡Р°С‚СЊ: Telegram ID, РёРјСЏ, username, РЅРѕРјРµСЂ С‚РµР»РµС„РѕРЅР°, "
        "Р°РґСЂРµСЃ РґРѕСЃС‚Р°РІРєРё, РґР°РЅРЅС‹Рµ, РІРІРµРґС‘РЅРЅС‹Рµ РїРѕР»СЊР·РѕРІР°С‚РµР»РµРј РІСЂСѓС‡РЅСѓСЋ.\n\n"
        "2. Р¦РµР»Рё РѕР±СЂР°Р±РѕС‚РєРё\n"
        "Р”Р°РЅРЅС‹Рµ РёСЃРїРѕР»СЊР·СѓСЋС‚СЃСЏ РґР»СЏ СЂР°Р±РѕС‚С‹ Р±РѕС‚Р°, РѕС„РѕСЂРјР»РµРЅРёСЏ Рё РІС‹РїРѕР»РЅРµРЅРёСЏ "
        "Р·Р°РєР°Р·РѕРІ, РґРѕСЃС‚Р°РІРєРё С‚РѕРІР°СЂРѕРІ, СЃРІСЏР·Рё СЃ РїРѕР»СЊР·РѕРІР°С‚РµР»РµРј.\n\n"
        "3. РџРµСЂРµРґР°С‡Р° РґР°РЅРЅС‹С… С‚СЂРµС‚СЊРёРј Р»РёС†Р°Рј\n"
        "Р”Р°РЅРЅС‹Рµ РЅРµ РїРµСЂРµРґР°СЋС‚СЃСЏ С‚СЂРµС‚СЊРёРј Р»РёС†Р°Рј, Р·Р° РёСЃРєР»СЋС‡РµРЅРёРµРј СЃР»СѓР¶Р± РґРѕСЃС‚Р°РІРєРё "
        "Рё С‚СЂРµР±РѕРІР°РЅРёР№ Р·Р°РєРѕРЅРѕРґР°С‚РµР»СЊСЃС‚РІР° Р Р¤.\n\n"
        "4. РҐСЂР°РЅРµРЅРёРµ Рё СѓРґР°Р»РµРЅРёРµ\n"
        "Р”Р°РЅРЅС‹Рµ С…СЂР°РЅСЏС‚СЃСЏ РґРѕ РІС‹РїРѕР»РЅРµРЅРёСЏ Р·Р°РєР°Р·Р° РёР»Рё РґРѕ СѓРґР°Р»РµРЅРёСЏ РїРѕР»СЊР·РѕРІР°С‚РµР»РµРј "
        "(РєРѕРјР°РЅРґР° /delete_me).\n\n"
        "5. РџСЂР°РІР° РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ\n"
        "РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РёРјРµРµС‚ РїСЂР°РІРѕ РЅР° РїРѕР»СѓС‡РµРЅРёРµ РёРЅС„РѕСЂРјР°С†РёРё, РёСЃРїСЂР°РІР»РµРЅРёРµ, "
        "СѓРґР°Р»РµРЅРёРµ РґР°РЅРЅС‹С…, РѕС‚Р·С‹РІ СЃРѕРіР»Р°СЃРёСЏ (/withdraw)."
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "docs:terms")
async def show_terms(callback: CallbackQuery):
    text = (
        "РџРћР›Р¬Р—РћР’РђРўР•Р›Р¬РЎРљРћР• РЎРћР“Р›РђРЁР•РќРР•\n\n"
        "1. РћРїРёСЃР°РЅРёРµ СЃРµСЂРІРёСЃР°\n"
        "Р‘РѕС‚ РїСЂРµРґРѕСЃС‚Р°РІР»СЏРµС‚ РёРЅС„РѕСЂРјР°С†РёСЋ, РѕС„РѕСЂРјР»СЏРµС‚ Р·Р°РєР°Р·С‹, РїСЂРёРЅРёРјР°РµС‚ РґР°РЅРЅС‹Рµ "
        "РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ.\n\n"
        "2. РЈСЃР»РѕРІРёСЏ РёСЃРїРѕР»СЊР·РѕРІР°РЅРёСЏ\n"
        "РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РѕР±СЏР·СѓРµС‚СЃСЏ РїСЂРµРґРѕСЃС‚Р°РІР»СЏС‚СЊ РєРѕСЂСЂРµРєС‚РЅС‹Рµ РґР°РЅРЅС‹Рµ, РЅРµ "
        "РёСЃРїРѕР»СЊР·РѕРІР°С‚СЊ Р±РѕС‚Р° РґР»СЏ РїСЂРѕС‚РёРІРѕРїСЂР°РІРЅС‹С… РґРµР№СЃС‚РІРёР№.\n\n"
        "3. РџР»Р°С‚РЅС‹Рµ РїРѕРґРїРёСЃРєРё\n"
        "РћС„РѕСЂРјР»РµРЅРёРµ Р·Р°РєР°Р·РѕРІ РјРѕР¶РµС‚ С‚СЂРµР±РѕРІР°С‚СЊ Р°РєС‚РёРІРЅРѕР№ РїРѕРґРїРёСЃРєРё. "
        "РЎС‚РѕРёРјРѕСЃС‚СЊ Рё СЃСЂРѕРє СѓРєР°Р·Р°РЅС‹ РІ СЂР°Р·РґРµР»Рµ В«РњРѕСЏ РїРѕРґРїРёСЃРєР°В».\n\n"
        "4. Р‘Р»РѕРєРёСЂРѕРІРєР°\n"
        "РђРґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂ РІРїСЂР°РІРµ Р·Р°Р±Р»РѕРєРёСЂРѕРІР°С‚СЊ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ РїРѕ РѕСЃРЅРѕРІР°РЅРёСЏРј, "
        "СѓРєР°Р·Р°РЅРЅС‹Рј РІ Р±РѕС‚Рµ (РєРѕРґС‹ B01вЂ“B08).\n\n"
        "5. РћРіСЂР°РЅРёС‡РµРЅРёРµ РѕС‚РІРµС‚СЃС‚РІРµРЅРЅРѕСЃС‚Рё\n"
        "Р’Р»Р°РґРµР»РµС† Р±РѕС‚Р° РЅРµ РЅРµСЃС‘С‚ РѕС‚РІРµС‚СЃС‚РІРµРЅРЅРѕСЃС‚СЊ Р·Р° СЃР±РѕРё Telegram, "
        "РґРµР№СЃС‚РІРёСЏ С‚СЂРµС‚СЊРёС… Р»РёС†, РЅРµРІРµСЂРЅС‹Рµ РґР°РЅРЅС‹Рµ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ."
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "reg:agree")
async def accept_agreement(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, user: User
):
    from datetime import datetime

    user.agreement_accepted = True
    user.agreement_date = datetime.utcnow()
    user.agreement_version = "2.1"
    await session.commit()

    await state.set_state(RegistrationStates.waiting_for_delivery_type)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="рџљљ Р”РѕСЃС‚Р°РІРєР° РєСѓСЂСЊРµСЂРѕРј", callback_data="reg:delivery:courier")
    builder.button(text="рџЏ  РЎР°РјРѕРІС‹РІРѕР·", callback_data="reg:delivery:pickup")
    builder.button(text="рџ“Ќ РџСѓРЅРєС‚ РІС‹РґР°С‡Рё", callback_data="reg:delivery:pickup_point")
    builder.adjust(1)

    await callback.message.edit_text(
        "РљР°Рє РІС‹ С…РѕС‚РёС‚Рµ РїРѕР»СѓС‡Р°С‚СЊ Р·Р°РєР°Р·С‹?",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("reg:delivery:"))
async def select_delivery_type(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, user: User
):
    dtype = callback.data.split(":")[2]
    delivery_map = {
        "courier": DeliveryType.courier,
        "pickup": DeliveryType.pickup,
        "pickup_point": DeliveryType.pickup_point,
    }
    delivery_type = delivery_map[dtype]
    await state.update_data(delivery_type=delivery_type.value)

    if delivery_type == DeliveryType.pickup_point:
        points = await session.execute(
            select(PickupPoint).where(PickupPoint.active == True)
        )
        pickup_points = points.scalars().all()
        if pickup_points:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            for pp in pickup_points:
                builder.button(
                    text=pp.name, callback_data=f"reg:pickup:{pp.id}"
                )
            builder.adjust(1)
            await callback.message.edit_text(
                "Р’С‹Р±РµСЂРёС‚Рµ РїСѓРЅРєС‚ РІС‹РґР°С‡Рё:",
                reply_markup=builder.as_markup(),
            )
            await callback.answer()
            await state.set_state(RegistrationStates.waiting_for_pickup_point)
            return

    if delivery_type == DeliveryType.courier:
        await state.set_state(RegistrationStates.waiting_for_address)
        await callback.message.edit_text(
            "РђР”Р Р•РЎ Р”РћРЎРўРђР’РљР\n\n"
            "Р’Р°С€ Р°РґСЂРµСЃ РёСЃРїРѕР»СЊР·СѓРµС‚СЃСЏ С‚РѕР»СЊРєРѕ РґР»СЏ РѕС„РѕСЂРјР»РµРЅРёСЏ Рё РІС‹РїРѕР»РЅРµРЅРёСЏ РґРѕСЃС‚Р°РІРєРё. "
            "РџРѕСЃР»Рµ Р·Р°РІРµСЂС€РµРЅРёСЏ Р·Р°РєР°Р·Р° РІС‹ РјРѕР¶РµС‚Рµ СѓРґР°Р»РёС‚СЊ РґР°РЅРЅС‹Рµ РєРѕРјР°РЅРґРѕР№ /delete_me.\n\n"
            "РЈРєР°Р¶РёС‚Рµ Р°РґСЂРµСЃ РґРѕСЃС‚Р°РІРєРё (СѓР»РёС†Р°, РґРѕРј, РєРІР°СЂС‚РёСЂР°):"
        )
    else:
        await state.set_state(RegistrationStates.waiting_for_phone)
        await callback.message.edit_text(
            "РЈРєР°Р¶РёС‚Рµ РІР°С€ РєРѕРЅС‚Р°РєС‚РЅС‹Р№ С‚РµР»РµС„РѕРЅ (РЅР°РїСЂРёРјРµСЂ, +7 999 123-45-67):"
        )

    await callback.answer()


@router.callback_query(F.data.startswith("reg:pickup:"))
async def select_pickup_point(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
):
    pp_id = int(callback.data.split(":")[2])
    await state.update_data(pickup_point_id=pp_id)
    await state.set_state(RegistrationStates.waiting_for_phone)
    await callback.message.edit_text(
        "РЈРєР°Р¶РёС‚Рµ РІР°С€ РєРѕРЅС‚Р°РєС‚РЅС‹Р№ С‚РµР»РµС„РѕРЅ (РЅР°РїСЂРёРјРµСЂ, +7 999 123-45-67):"
    )
    await callback.answer()


@router.message(RegistrationStates.waiting_for_address)
async def enter_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text.strip())
    await state.set_state(RegistrationStates.waiting_for_phone)
    await message.answer(
        "РЈРєР°Р¶РёС‚Рµ РІР°С€ РєРѕРЅС‚Р°РєС‚РЅС‹Р№ С‚РµР»РµС„РѕРЅ (РЅР°РїСЂРёРјРµСЂ, +7 999 123-45-67):"
    )


@router.message(RegistrationStates.waiting_for_phone)
async def enter_phone(message: Message, state: FSMContext, session: AsyncSession):
    phone = message.text.strip()
    digits = "".join(filter(str.isdigit, phone))
    if len(digits) < 10:
        await message.answer(
            "РќРѕРјРµСЂ С‚РµР»РµС„РѕРЅР° РґРѕР»Р¶РµРЅ СЃРѕРґРµСЂР¶Р°С‚СЊ РјРёРЅРёРјСѓРј 10 С†РёС„СЂ. "
            "РџРѕР¶Р°Р»СѓР№СЃС‚Р°, РІРІРµРґРёС‚Рµ РєРѕСЂСЂРµРєС‚РЅС‹Р№ РЅРѕРјРµСЂ:"
        )
        return

    await state.update_data(phone=phone)
    await state.set_state(RegistrationStates.waiting_for_confirm)

    data = await state.get_data()
    delivery_labels = {
        "courier": "рџљљ Р”РѕСЃС‚Р°РІРєР° РєСѓСЂСЊРµСЂРѕРј",
        "pickup": "рџЏ  РЎР°РјРѕРІС‹РІРѕР·",
        "pickup_point": "рџ“Ќ РџСѓРЅРєС‚ РІС‹РґР°С‡Рё",
    }
    dt = data.get("delivery_type", "courier")
    address = data.get("address", "вЂ”")

    if data.get("pickup_point_id"):
        pp = await session.get(
            PickupPoint, data["pickup_point_id"]
        )
        address = pp.address if pp else address

    text = (
        "РџР РћР’Р•Р Р¬РўР• Р”РђРќРќР«Р•\n\n"
        f"РўРёРї РїРѕР»СѓС‡РµРЅРёСЏ: {delivery_labels.get(dt, dt)}\n"
        f"РђРґСЂРµСЃ: {address}\n"
        f"РўРµР»РµС„РѕРЅ: {phone}\n\n"
        "Р’СЃС‘ РІРµСЂРЅРѕ?"
    )

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="вњ… РЎРѕС…СЂР°РЅРёС‚СЊ", callback_data="reg:save")
    builder.button(text="вњЏпёЏ РР·РјРµРЅРёС‚СЊ", callback_data="reg:change")
    builder.adjust(2)

    await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data == "reg:save")
async def save_registration(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    user: User,
):
    data = await state.get_data()

    user.phone = data.get("phone", user.phone)
    user.address = data.get("address", user.address)
    user.delivery_type = DeliveryType(data.get("delivery_type", "courier"))
    user.pickup_point_id = data.get("pickup_point_id")
    user.agreement_accepted = True

    await session.commit()

    if settings.subscription_enabled:
        await create_trial_subscription(session, user.id)

    await state.clear()

    await callback.message.edit_text(
        "вњ… Р РµРіРёСЃС‚СЂР°С†РёСЏ Р·Р°РІРµСЂС€РµРЅР°!\n\n"
        "РўРµРїРµСЂСЊ РІС‹ РјРѕР¶РµС‚Рµ РїСЂРѕСЃРјР°С‚СЂРёРІР°С‚СЊ С‚РѕРІР°СЂС‹ Рё РѕС„РѕСЂРјР»СЏС‚СЊ Р·Р°РєР°Р·С‹.",
        reply_markup=get_main_user_keyboard(user.is_admin).as_markup(resize_keyboard=True),
    )
    await callback.answer()


@router.callback_query(F.data == "reg:change")
async def change_registration(
    callback: CallbackQuery, state: FSMContext
):
    await state.set_state(RegistrationStates.waiting_for_delivery_type)
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="рџљљ Р”РѕСЃС‚Р°РІРєР° РєСѓСЂСЊРµСЂРѕРј", callback_data="reg:delivery:courier")
    builder.button(text="рџЏ  РЎР°РјРѕРІС‹РІРѕР·", callback_data="reg:delivery:pickup")
    builder.button(text="рџ“Ќ РџСѓРЅРєС‚ РІС‹РґР°С‡Рё", callback_data="reg:delivery:pickup_point")
    builder.adjust(1)
    await callback.message.edit_text(
        "РљР°Рє РІС‹ С…РѕС‚РёС‚Рµ РїРѕР»СѓС‡Р°С‚СЊ Р·Р°РєР°Р·С‹?",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()

