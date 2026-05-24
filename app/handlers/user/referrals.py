from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, Referral, ReferralStatus
from app.keyboards.user import get_referral_keyboard
from app.services.referral import get_referral_stats, create_referral_link
from app.utils.helpers import format_price

router = Router()


@router.message(F.text == "рџ‘Ґ РџСЂРёРіР»Р°СЃРёС‚СЊ РґСЂСѓР·РµР№")
async def show_referral(message: Message, user: User, session: AsyncSession):
    stats = await get_referral_stats(session, user.id)

    lines = [
        "рџ‘Ґ Р РµС„РµСЂР°Р»СЊРЅР°СЏ РїСЂРѕРіСЂР°РјРјР°\n",
        f"Р’С‹ РїСЂРёРіР»Р°СЃРёР»Рё: {stats['total']} С‡РµР»РѕРІРµРє\n",
    ]

    for ref in stats.get("referrals", []):
        invited = await session.get(User, ref.invited_user_id)
        name = invited.name if invited else "РќРµРёР·РІРµСЃС‚РЅРѕ"
        status_map = {
            ReferralStatus.registered: "Р·Р°СЂРµРіРёСЃС‚СЂРёСЂРѕРІР°РЅ вЂ” Р¶РґС‘Рј РїРµСЂРІРѕРіРѕ Р·Р°РєР°Р·Р°",
            ReferralStatus.first_order: "Р·Р°РєР°Р· РІС‹РїРѕР»РЅРµРЅ вЂ” Р±РѕРЅСѓСЃ РЅР°С‡РёСЃР»СЏРµС‚СЃСЏ",
            ReferralStatus.bonus_given: "Р·Р°РєР°Р· РІС‹РїРѕР»РЅРµРЅ вЂ” Р±РѕРЅСѓСЃ РЅР°С‡РёСЃР»РµРЅ",
        }
        status_text = status_map.get(ref.status, "РЅРµ Р°РєС‚РёРІРµРЅ")
        lines.append(f"- {name} вЂ” {status_text}")

    link = await create_referral_link(user)
    lines.append(f"\nР’Р°С€Р° СЂРµС„РµСЂР°Р»СЊРЅР°СЏ СЃСЃС‹Р»РєР°:\n{link}")

    await message.answer("\n".join(lines), reply_markup=get_referral_keyboard())


@router.callback_query(F.data == "referral:share")
async def share_referral_link(callback: CallbackQuery, user: User):
    link = await create_referral_link(user)
    await callback.message.answer(
        f"рџ”— Р’Р°С€Р° СЂРµС„РµСЂР°Р»СЊРЅР°СЏ СЃСЃС‹Р»РєР°:\n{link}\n\n"
        f"РџРѕРґРµР»РёС‚РµСЃСЊ РµР№ СЃ РґСЂСѓР·СЊСЏРјРё!"
    )
    await callback.answer()


@router.callback_query(F.data == "referral:stats")
async def referral_stats(callback: CallbackQuery, user: User, session: AsyncSession):
    stats = await get_referral_stats(session, user.id)
    await callback.message.edit_text(
        f"рџ“Љ РЎС‚Р°С‚РёСЃС‚РёРєР°:\n\n"
        f"РџСЂРёРіР»Р°С€РµРЅРѕ: {stats['total']}\n"
        f"РђРєС‚РёРІРЅС‹С…: {stats['active']}\n"
        f"РћР¶РёРґР°СЋС‚ Р·Р°РєР°Р·: {stats['pending']}"
    )
    await callback.answer()

