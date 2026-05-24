from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.user import get_main_user_keyboard
from app.database.models import User, Cart, Referral, UserBalance
from app.services.purchase import get_current_purchase
from app.services.referral import process_referral
from app.config import settings
from app.handlers.user.registration import check_registration

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, user: User, session: AsyncSession):
    purchase = await get_current_purchase(session)
    status_text = (
        f"РўРµРєСѓС‰Р°СЏ Р·Р°РєСѓРїРєР°: {purchase.name} ({purchase.status.value})"
        if purchase
        else "РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё"
    )

    if not user.agreement_accepted:
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(text="рџ“ќ Р—Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°С‚СЊСЃСЏ", callback_data="reg:start")
        builder.adjust(1)
        await message.answer(
            f"рџ‘‹ Р”РѕР±СЂРѕ РїРѕР¶Р°Р»РѕРІР°С‚СЊ, {user.name or user.username}!\n\n"
            f"Р”Р»СЏ РЅР°С‡Р°Р»Р° СЂР°Р±РѕС‚С‹ РЅРµРѕР±С…РѕРґРёРјРѕ Р·Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°С‚СЊСЃСЏ.\n\n"
            f"{status_text}",
            reply_markup=builder.as_markup(),
        )
        return

    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref"):
        ref_code = args[1]
        if not user.referred_by:
            inviter = await process_referral(session, user, ref_code)
            if inviter:
                await message.bot.send_message(
                    inviter.telegram_id,
                    f"рџЋ‰ Р’Р°С€ РїСЂРёРіР»Р°С€С‘РЅРЅС‹Р№ @{user.username or user.name} "
                    f"Р·Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°Р»СЃСЏ(Р°СЃСЊ) РІ Р±РѕС‚Рµ!"
                )

    await message.answer(
        f"рџ‘‹ Р”РѕР±СЂРѕ РїРѕР¶Р°Р»РѕРІР°С‚СЊ, {user.name or user.username}!\n\n"
        f"{status_text}\n\n"
        f"РСЃРїРѕР»СЊР·СѓР№С‚Рµ РјРµРЅСЋ РЅРёР¶Рµ РґР»СЏ РЅР°РІРёРіР°С†РёРё.",
        reply_markup=get_main_user_keyboard(user.is_admin).as_markup(resize_keyboard=True),
    )


@router.message(Command("cancel"))
@router.message(F.text == "вќЊ РћС‚РјРµРЅРёС‚СЊ")
async def cmd_cancel(message: Message, state: FSMContext, user: User):
    await state.clear()
    await message.answer(
        "Р”РµР№СЃС‚РІРёРµ РѕС‚РјРµРЅРµРЅРѕ.",
        reply_markup=get_main_user_keyboard(user.is_admin).as_markup(resize_keyboard=True),
    )


@router.message(Command("policy"))
async def cmd_policy(message: Message):
    await message.answer(
        "РџРћР›РРўРРљРђ РљРћРќР¤РР”Р•РќР¦РРђР›Р¬РќРћРЎРўР\n\n"
        "1. Р‘РѕС‚ РјРѕР¶РµС‚ РїРѕР»СѓС‡Р°С‚СЊ: Telegram ID, РёРјСЏ, username, РЅРѕРјРµСЂ С‚РµР»РµС„РѕРЅР°, "
        "Р°РґСЂРµСЃ РґРѕСЃС‚Р°РІРєРё.\n"
        "2. Р”Р°РЅРЅС‹Рµ РёСЃРїРѕР»СЊР·СѓСЋС‚СЃСЏ РґР»СЏ СЂР°Р±РѕС‚С‹ Р±РѕС‚Р°, РѕС„РѕСЂРјР»РµРЅРёСЏ Рё РІС‹РїРѕР»РЅРµРЅРёСЏ Р·Р°РєР°Р·РѕРІ.\n"
        "3. Р”Р°РЅРЅС‹Рµ РЅРµ РїРµСЂРµРґР°СЋС‚СЃСЏ С‚СЂРµС‚СЊРёРј Р»РёС†Р°Рј (РєСЂРѕРјРµ СЃР»СѓР¶Р± РґРѕСЃС‚Р°РІРєРё).\n"
        "4. РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РјРѕР¶РµС‚ СѓРґР°Р»РёС‚СЊ РґР°РЅРЅС‹Рµ РєРѕРјР°РЅРґРѕР№ /delete_me\n"
        "5. РћС‚Р·С‹РІ СЃРѕРіР»Р°СЃРёСЏ: /withdraw\n\n"
        "РџРѕР»РЅС‹Р№ С‚РµРєСЃС‚: СЂР°Р·РґРµР» В«Р®СЂРёРґРёС‡РµСЃРєРёРµ РґРѕРєСѓРјРµРЅС‚С‹В» РІ РїСЂРѕС„РёР»Рµ."
    )


@router.message(Command("terms"))
async def cmd_terms(message: Message):
    await message.answer(
        "РџРћР›Р¬Р—РћР’РђРўР•Р›Р¬РЎРљРћР• РЎРћР“Р›РђРЁР•РќРР•\n\n"
        "1. РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РѕР±СЏР·СѓРµС‚СЃСЏ РїСЂРµРґРѕСЃС‚Р°РІР»СЏС‚СЊ РєРѕСЂСЂРµРєС‚РЅС‹Рµ РґР°РЅРЅС‹Рµ.\n"
        "2. РћС„РѕСЂРјР»РµРЅРёРµ Р·Р°РєР°Р·РѕРІ РјРѕР¶РµС‚ С‚СЂРµР±РѕРІР°С‚СЊ Р°РєС‚РёРІРЅРѕР№ РїРѕРґРїРёСЃРєРё.\n"
        "3. РђРґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂ РІРїСЂР°РІРµ Р·Р°Р±Р»РѕРєРёСЂРѕРІР°С‚СЊ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ РїРѕ РѕСЃРЅРѕРІР°РЅРёСЏРј B01вЂ“B08.\n"
        "4. Р’Р»Р°РґРµР»РµС† Р±РѕС‚Р° РЅРµ РЅРµСЃС‘С‚ РѕС‚РІРµС‚СЃС‚РІРµРЅРЅРѕСЃС‚СЊ Р·Р° СЃР±РѕРё Telegram.\n"
        "5. РџРѕР»РЅС‹Р№ С‚РµРєСЃС‚: СЂР°Р·РґРµР» В«Р®СЂРёРґРёС‡РµСЃРєРёРµ РґРѕРєСѓРјРµРЅС‚С‹В» РІ РїСЂРѕС„РёР»Рµ."
    )


@router.message(Command("delete_me"))
@router.callback_query(F.data == "profile:delete_me")
async def cmd_delete_me(event, session: AsyncSession, user: User):
    text = (
        "рџ—‘ РЈР”РђР›Р•РќРР• РђРљРљРђРЈРќРўРђ\n\n"
        "Р’СЃРµ РІР°С€Рё РїРµСЂСЃРѕРЅР°Р»СЊРЅС‹Рµ РґР°РЅРЅС‹Рµ (РёРјСЏ, С‚РµР»РµС„РѕРЅ, Р°РґСЂРµСЃ, "
        "РёСЃС‚РѕСЂРёСЏ Р·Р°РєР°Р·РѕРІ, Р±Р°Р»Р»С‹) Р±СѓРґСѓС‚ Р±РµР·РІРѕР·РІСЂР°С‚РЅРѕ СѓРґР°Р»РµРЅС‹ "
        "РёР»Рё РѕР±РµР·Р»РёС‡РµРЅС‹.\n\n"
        "Р­С‚Рѕ РґРµР№СЃС‚РІРёРµ РЅРµРѕР±СЂР°С‚РёРјРѕ.\n\n"
        "Р”Р»СЏ РїРѕРґС‚РІРµСЂР¶РґРµРЅРёСЏ РІРІРµРґРёС‚Рµ СЃР»РѕРІРѕ РЈР”РђР›РРўР¬:"
    )
    if isinstance(event, Message):
        await event.answer(text)
    else:
        await event.message.edit_text(text)
        await event.answer()


@router.message(F.text == "РЈР”РђР›РРўР¬")
async def confirm_delete(message: Message, user: User, session: AsyncSession):
    if not user.agreement_accepted:
        await message.answer("РќРµС‚ РґР°РЅРЅС‹С… РґР»СЏ СѓРґР°Р»РµРЅРёСЏ.")
        return

    user.name = None
    user.phone = None
    user.address = None
    user.username = None
    user.agreement_accepted = False
    user.agreement_date = None
    user.agreement_version = None
    user.is_blocked = True

    await session.execute(
        delete(Cart).where(Cart.user_id == user.id)
    )

    balance = await session.execute(
        select(UserBalance).where(UserBalance.user_id == user.id)
    )
    bal = balance.scalar_one_or_none()
    if bal:
        bal.points_balance = 0

    await session.commit()

    await message.answer(
        "вњ… Р’Р°С€Рё РґР°РЅРЅС‹Рµ СѓРґР°Р»РµРЅС‹.\n\n"
        "Р”Р»СЏ РїРѕРІС‚РѕСЂРЅРѕРіРѕ РёСЃРїРѕР»СЊР·РѕРІР°РЅРёСЏ Р±РѕС‚Р° РЅР°Р¶РјРёС‚Рµ /start."
    )


@router.message(Command("withdraw"))
@router.callback_query(F.data == "profile:withdraw")
async def cmd_withdraw(event, session: AsyncSession, user: User):
    user.agreement_accepted = False
    user.agreement_date = None
    user.agreement_version = None
    await session.commit()

    text = (
        "рџљ« РЎРѕРіР»Р°СЃРёРµ РѕС‚РѕР·РІР°РЅРѕ.\n\n"
        "Р’С‹ РЅРµ РјРѕР¶РµС‚Рµ РѕС„РѕСЂРјР»СЏС‚СЊ Р·Р°РєР°Р·С‹, РЅРѕ РјРѕР¶РµС‚Рµ РїСЂРѕСЃРјР°С‚СЂРёРІР°С‚СЊ РєР°С‚Р°Р»РѕРі.\n\n"
        "Р”Р»СЏ РІРѕР·РѕР±РЅРѕРІР»РµРЅРёСЏ РЅР°Р¶РјРёС‚Рµ /start Рё РїСЂРёРјРёС‚Рµ СѓСЃР»РѕРІРёСЏ."
    )
    if isinstance(event, Message):
        await event.answer(text)
    else:
        await event.message.edit_text(text)
        await event.answer()


@router.message(F.text == "в„№ РџРѕРјРѕС‰СЊ")
async def cmd_help(message: Message):
    await message.answer(
        "рџ¤– Р‘РѕС‚ РґР»СЏ СЃРѕРІРјРµСЃС‚РЅС‹С… Р·Р°РєСѓРїРѕРє СЂР°Р№РѕРЅР°\n\n"
        "рџ“¦ РўРѕРІР°СЂС‹ вЂ” РїСЂРѕСЃРјРѕС‚СЂ Рё Р·Р°РєР°Р· С‚РѕРІР°СЂРѕРІ\n"
        "рџ›’ РњРѕР№ Р·Р°РєР°Р· вЂ” РїСЂРѕСЃРјРѕС‚СЂ Рё СЂРµРґР°РєС‚РёСЂРѕРІР°РЅРёРµ РєРѕСЂР·РёРЅС‹\n"
        "рџ‘¤ РњРѕР№ РїСЂРѕС„РёР»СЊ вЂ” РёРЅС„РѕСЂРјР°С†РёСЏ Рѕ РІР°СЃ\n"
        "рџ’і РњРѕСЏ РїРѕРґРїРёСЃРєР° вЂ” СѓРїСЂР°РІР»РµРЅРёРµ РїРѕРґРїРёСЃРєРѕР№\n"
        "рџ‘Ґ РџСЂРёРіР»Р°СЃРёС‚СЊ РґСЂСѓР·РµР№ вЂ” СЂРµС„РµСЂР°Р»СЊРЅР°СЏ РїСЂРѕРіСЂР°РјРјР°\n"
        "рџ“„ /policy вЂ” РџРѕР»РёС‚РёРєР° РєРѕРЅС„РёРґРµРЅС†РёР°Р»СЊРЅРѕСЃС‚Рё\n"
        "рџ“„ /terms вЂ” РџРѕР»СЊР·РѕРІР°С‚РµР»СЊСЃРєРѕРµ СЃРѕРіР»Р°С€РµРЅРёРµ\n"
        "рџ—‘ /delete_me вЂ” СѓРґР°Р»РёС‚СЊ РІСЃРµ РґР°РЅРЅС‹Рµ\n"
        "рџљ« /withdraw вЂ” РѕС‚РѕР·РІР°С‚СЊ СЃРѕРіР»Р°СЃРёРµ\n"
        "вќЊ /cancel вЂ” РѕС‚РјРµРЅРёС‚СЊ С‚РµРєСѓС‰РµРµ РґРµР№СЃС‚РІРёРµ\n\n"
        "РџРѕ РІРѕРїСЂРѕСЃР°Рј РѕР±СЂР°С‰Р°Р№С‚РµСЃСЊ Рє Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂСѓ."
    )


@router.message(F.text == "рџ”™ РќР°Р·Р°Рґ РІ РіР»Р°РІРЅРѕРµ РјРµРЅСЋ")
async def back_to_main(message: Message, user: User):
    await message.answer(
        "Р“Р»Р°РІРЅРѕРµ РјРµРЅСЋ:",
        reply_markup=get_main_user_keyboard(user.is_admin).as_markup(resize_keyboard=True),
    )

