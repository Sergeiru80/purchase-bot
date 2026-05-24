from __future__ import annotations

from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database.models import User, BlockReason, BLOCK_REASON_LABELS, BLOCK_REASON_DEFAULT_DAYS
from app.services.subscription import suspend_subscription
from app.services.admin_roles import is_manager_or_super

router = Router()


class BlockUserStates(StatesGroup):
    waiting_for_user = State()
    waiting_for_reason = State()
    waiting_for_duration = State()
    waiting_for_comment = State()


@router.message(F.text == "рџљ« Р—Р°Р±Р»РѕРєРёСЂРѕРІР°С‚СЊ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ")
@router.callback_query(F.data == "users:block")
async def block_user_start(event, state: FSMContext, user: User):
    if not is_manager_or_super(user):
        await (event.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°") if hasattr(event, "answer") else event.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°"))
        return

    await state.set_state(BlockUserStates.waiting_for_user)
    text = "Р’РІРµРґРёС‚Рµ Telegram ID РёР»Рё @username РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ РґР»СЏ Р±Р»РѕРєРёСЂРѕРІРєРё:"
    if hasattr(event, "message"):
        await event.message.answer(text)
    else:
        await event.message.edit_text(text)


@router.message(BlockUserStates.waiting_for_user)
async def block_user_select(message: Message, state: FSMContext, session: AsyncSession):
    text = message.text.strip()
    query = select(User)
    if text.startswith("@"):
        query = query.where(User.username == text[1:])
    else:
        try:
            query = query.where(User.telegram_id == int(text))
        except ValueError:
            await message.answer("РќРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ ID")
            return

    result = await session.execute(query)
    target = result.scalar_one_or_none()
    if not target:
        await message.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ")
        return

    await state.update_data(target_user_id=target.id)
    await state.set_state(BlockUserStates.waiting_for_reason)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for code in BlockReason:
        label = BLOCK_REASON_LABELS.get(code, code.value)
        builder.button(text=f"{code.value} вЂ” {label}", callback_data=f"block:reason:{code.value}")
    builder.adjust(1)

    await message.answer(
        f"РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ: {target.name} (@{target.username})\n"
        f"Р’С‹Р±РµСЂРёС‚Рµ РїСЂРёС‡РёРЅСѓ Р±Р»РѕРєРёСЂРѕРІРєРё:",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(
    BlockUserStates.waiting_for_reason,
    F.data.startswith("block:reason:"),
)
async def block_user_reason(callback: CallbackQuery, state: FSMContext):
    reason_code = callback.data.split(":")[2]
    reason = BlockReason(reason_code)
    default_days = BLOCK_REASON_DEFAULT_DAYS.get(reason, 14)

    await state.update_data(reason_code=reason_code, default_days=default_days)
    await state.set_state(BlockUserStates.waiting_for_duration)

    if default_days == 0:
        await state.update_data(duration=0, permanent=True)
        await state.set_state(BlockUserStates.waiting_for_comment)
        if reason == BlockReason.B08:
            await callback.message.edit_text(
                "Р’РІРµРґРёС‚Рµ РєРѕРјРјРµРЅС‚Р°СЂРёР№ Рє Р±Р»РѕРєРёСЂРѕРІРєРµ (РѕР±СЏР·Р°С‚РµР»СЊРЅРѕ РґР»СЏ B08):"
            )
        else:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(text="вњ… РџРѕРґС‚РІРµСЂРґРёС‚СЊ Р±Р»РѕРєРёСЂРѕРІРєСѓ", callback_data="block:confirm")
            builder.adjust(1)
            await callback.message.edit_text(
                "РџРѕРґС‚РІРµСЂРґРёС‚Рµ РїРѕСЃС‚РѕСЏРЅРЅСѓСЋ Р±Р»РѕРєРёСЂРѕРІРєСѓ:",
                reply_markup=builder.as_markup(),
            )
    else:
        await callback.message.edit_text(
            f"РЎСЂРѕРє РїРѕ СѓРјРѕР»С‡Р°РЅРёСЋ: {default_days} РґРЅРµР№.\n"
            f"Р’РІРµРґРёС‚Рµ РЅРѕРІС‹Р№ СЃСЂРѕРє (РѕС‚ {max(1, int(default_days * 0.5))} "
            f"РґРѕ {int(default_days * 1.5)} РґРЅРµР№) РёР»Рё 0 РґР»СЏ РїРѕРґС‚РІРµСЂР¶РґРµРЅРёСЏ:"
        )
    await callback.answer()


@router.message(BlockUserStates.waiting_for_duration)
async def block_user_duration(message: Message, state: FSMContext):
    try:
        days = int(message.text.strip())
    except ValueError:
        await message.answer("Р’РІРµРґРёС‚Рµ С‡РёСЃР»Рѕ РґРЅРµР№.")
        return

    data = await state.get_data()
    default_days = data.get("default_days", 14)
    min_days = max(1, int(default_days * 0.5))
    max_days = int(default_days * 1.5)

    if days != 0 and (days < min_days or days > max_days):
        await message.answer(f"Р’РІРµРґРёС‚Рµ С‡РёСЃР»Рѕ РѕС‚ {min_days} РґРѕ {max_days} РёР»Рё 0 РґР»СЏ Р·РЅР°С‡РµРЅРёСЏ РїРѕ СѓРјРѕР»С‡Р°РЅРёСЋ ({default_days}).")
        return

    duration = days if days > 0 else default_days
    await state.update_data(duration=duration, permanent=False)

    data = await state.get_data()
    if data.get("reason_code") == "B08":
        await state.set_state(BlockUserStates.waiting_for_comment)
        await message.answer("Р’РІРµРґРёС‚Рµ РєРѕРјРјРµРЅС‚Р°СЂРёР№ Рє Р±Р»РѕРєРёСЂРѕРІРєРµ (РѕР±СЏР·Р°С‚РµР»СЊРЅРѕ РґР»СЏ B08):")
    else:
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(text="вњ… РџРѕРґС‚РІРµСЂРґРёС‚СЊ Р±Р»РѕРєРёСЂРѕРІРєСѓ", callback_data="block:confirm")
        builder.adjust(1)
        await message.answer(
            f"Р—Р°Р±Р»РѕРєРёСЂРѕРІР°С‚СЊ РЅР° {duration} РґРЅРµР№?",
            reply_markup=builder.as_markup(),
        )


@router.message(BlockUserStates.waiting_for_comment)
async def block_user_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    if data.get("reason_code") == "B08" and not message.text.strip():
        await message.answer("Р”Р»СЏ B08 РєРѕРјРјРµРЅС‚Р°СЂРёР№ РѕР±СЏР·Р°С‚РµР»РµРЅ.")
        return

    await state.update_data(comment=message.text.strip())
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="вњ… РџРѕРґС‚РІРµСЂРґРёС‚СЊ Р±Р»РѕРєРёСЂРѕРІРєСѓ", callback_data="block:confirm")
    builder.adjust(1)
    await message.answer("РџРѕРґС‚РІРµСЂРґРёС‚Рµ Р±Р»РѕРєРёСЂРѕРІРєСѓ:", reply_markup=builder.as_markup())


@router.callback_query(F.data == "block:confirm")
async def block_user_confirm(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, user: User
):
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°")
        return

    data = await state.get_data()
    target = await session.get(User, data["target_user_id"])
    if not target:
        await callback.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ")
        return

    reason_code = data["reason_code"]
    duration = data.get("duration", 14)
    permanent = data.get("permanent", False)
    comment = data.get("comment", "")

    reason_label = BLOCK_REASON_LABELS.get(BlockReason(reason_code), reason_code)
    target.is_blocked = True
    target.block_reason = f"{reason_code}: {reason_label}"
    if not permanent:
        target.block_expires = datetime.utcnow() + timedelta(days=duration)

    await session.commit()

    if settings.subscription_enabled and not permanent:
        await suspend_subscription(session, target.id, duration)

    bot = callback.bot
    text = (
        f"рџљ« Р’Р°С€ Р°РєРєР°СѓРЅС‚ Р·Р°Р±Р»РѕРєРёСЂРѕРІР°РЅ.\n"
        f"РџСЂРёС‡РёРЅР°: {reason_code} вЂ” {reason_label}\n"
        f"РЎСЂРѕРє: {duration if not permanent else 'РїРѕСЃС‚РѕСЏРЅРЅРѕ'} РґРЅРµР№\n"
        f"РљРѕРјРјРµРЅС‚Р°СЂРёР№: {comment}\n"
        f"Р”Р»СЏ СѓС‚РѕС‡РЅРµРЅРёР№ РѕР±СЂР°С‚РёС‚РµСЃСЊ Рє Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂСѓ."
    )
    try:
        await bot.send_message(target.telegram_id, text)
    except Exception:
        pass

    await callback.message.edit_text(
        f"вњ… РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ @{target.username or target.name} Р·Р°Р±Р»РѕРєРёСЂРѕРІР°РЅ.\n"
        f"РџСЂРёС‡РёРЅР°: {reason_code} вЂ” {reason_label}\n"
        f"РЎСЂРѕРє: {duration if not permanent else 'РїРѕСЃС‚РѕСЏРЅРЅРѕ'} РґРЅ."
    )
    await state.clear()
    await callback.answer()

