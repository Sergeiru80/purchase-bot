from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Referral, ReferralStatus, User, UserBalance
from app.utils.helpers import format_price

router = Router()


@router.message(F.text == "рџ‘Ґ Р РµС„РµСЂР°Р»СЊРЅР°СЏ СЃРёСЃС‚РµРјР°")
async def referral_admin(message: Message, user: User, session: AsyncSession):
    if not user.is_admin:
        return

    total_refs = await session.execute(
        select(func.count(Referral.id))
    )
    total = total_refs.scalar() or 0

    bonus_sum = await session.execute(
        select(func.sum(Referral.bonus_value))
    )
    total_bonus = bonus_sum.scalar() or 0

    await message.answer(
        f"рџ‘Ґ Р РµС„РµСЂР°Р»СЊРЅР°СЏ СЃРёСЃС‚РµРјР°\n\n"
        f"Р’СЃРµРіРѕ СЂРµС„РµСЂР°Р»РѕРІ: {total}\n"
        f"РЎСѓРјРјР° Р±РѕРЅСѓСЃРѕРІ: {format_price(total_bonus)}\n\n"
        f"РЈРїСЂР°РІР»РµРЅРёРµ РІ СЂР°Р·СЂР°Р±РѕС‚РєРµ."
    )

