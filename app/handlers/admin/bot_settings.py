from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User
from app.keyboards.admin import get_bot_settings_keyboard
from app.keyboards.common import get_cancel_keyboard
from app.services.admin_roles import is_manager_or_super
from app.config import settings

router = Router()

EDITABLE_SETTINGS = {
    "min_order_sum": {"min_order": "РњРёРЅРёРјР°Р»СЊРЅР°СЏ СЃСѓРјРјР° Р·Р°РєР°Р·Р° (в‚Ѕ)"},
    "min_quantity_per_item": {"min_qty": "РњРёРЅРёРјР°Р»СЊРЅРѕРµ РєРѕР»РёС‡РµСЃС‚РІРѕ"},
    "pickup_address": {"pickup_address": "РђРґСЂРµСЃ РІС‹РґР°С‡Рё"},
    "pickup_time": {"pickup_time": "Р’СЂРµРјСЏ РІС‹РґР°С‡Рё"},
    "subscription_enabled": {"subscription": "РџРѕРґРїРёСЃРєРё (РІРєР»/РІС‹РєР»)"},
}


class SettingsStates(StatesGroup):
    waiting_for_value = State()


@router.message(F.text == "вљ™ РќР°СЃС‚СЂРѕР№РєРё Р±РѕС‚Р°")
async def bot_settings_menu(message: Message, user: User):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await message.answer("РЈ РІР°СЃ РЅРµС‚ РїСЂР°РІ РґР»СЏ РЅР°СЃС‚СЂРѕР№РєРё Р±РѕС‚Р°.")
        return

    text = (
        "вљ™ РќРђРЎРўР РћР™РљР Р‘РћРўРђ\n\n"
        f"рџ“Џ РњРёРЅ. СЃСѓРјРјР° Р·Р°РєР°Р·Р°: {settings.min_order_sum} в‚Ѕ\n"
        f"рџ“Џ РњРёРЅ. РєРѕР»РёС‡РµСЃС‚РІРѕ: {settings.min_quantity_per_item}\n"
        f"рџ’і РџРѕРґРїРёСЃРєРё: {'вњ… Р’РєР»' if settings.subscription_enabled else 'вќЊ Р’С‹РєР»'}\n"
        f"рџ“Ќ РђРґСЂРµСЃ РІС‹РґР°С‡Рё: {settings.pickup_address or 'вЂ”'}\n"
        f"вЏ° Р’СЂРµРјСЏ РІС‹РґР°С‡Рё: {settings.pickup_time or 'вЂ”'}\n\n"
        "РќР°СЃС‚СЂРѕР№РєРё С…СЂР°РЅСЏС‚СЃСЏ РІ env-С„Р°Р№Р»Рµ Рё РїСЂРёРјРµРЅСЏСЋС‚СЃСЏ РїРѕСЃР»Рµ РїРµСЂРµР·Р°РїСѓСЃРєР°."
    )
    await message.answer(text, reply_markup=get_bot_settings_keyboard())


@router.callback_query(F.data.startswith("settings:"))
async def bot_settings_action(callback: CallbackQuery, state: FSMContext):
    action = callback.data.split(":")[1]
    labels = {
        "min_order": "РјРёРЅРёРјР°Р»СЊРЅСѓСЋ СЃСѓРјРјСѓ Р·Р°РєР°Р·Р° (в‚Ѕ)",
        "min_qty": "РјРёРЅРёРјР°Р»СЊРЅРѕРµ РєРѕР»РёС‡РµСЃС‚РІРѕ",
        "pickup_address": "Р°РґСЂРµСЃ РІС‹РґР°С‡Рё",
        "pickup_time": "РІСЂРµРјСЏ РІС‹РґР°С‡Рё",
    }

    if action == "subscription":
        new_val = not settings.subscription_enabled
        text = (
            f"рџ’і РџРѕРґРїРёСЃРєРё {'РІРєР»СЋС‡РµРЅС‹' if new_val else 'РІС‹РєР»СЋС‡РµРЅС‹'}.\n\n"
            "РР·РјРµРЅРµРЅРёРµ РІСЃС‚СѓРїРёС‚ РІ СЃРёР»Сѓ РїРѕСЃР»Рµ РїРµСЂРµР·Р°РїСѓСЃРєР° Р±РѕС‚Р°."
        )
        await callback.message.edit_text(text)
        await callback.answer()
        return

    label = labels.get(action)
    if not label:
        await callback.answer()
        return

    await state.update_data(setting_key=action)
    await state.set_state(SettingsStates.waiting_for_value)
    await callback.message.edit_text(
        f"Р’РІРµРґРёС‚Рµ {label}:",
        reply_markup=get_cancel_keyboard(),
    )
    await callback.answer()


@router.message(SettingsStates.waiting_for_value)
async def bot_settings_set_value(message: Message, state: FSMContext):
    value = message.text.strip()
    data = await state.get_data()
    key = data.get("setting_key", "")

    await state.clear()
    await message.answer(
        f"вњ… Р—РЅР°С‡РµРЅРёРµ СЃРѕС…СЂР°РЅРµРЅРѕ (РІСЃС‚СѓРїРёС‚ РІ СЃРёР»Сѓ РїРѕСЃР»Рµ РїРµСЂРµР·Р°РїСѓСЃРєР°).\n\n"
        f"{key}: {value}",
        reply_markup=get_bot_settings_keyboard(),
    )

