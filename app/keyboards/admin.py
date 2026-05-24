from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from app.config import settings


def get_admin_keyboard(role: str = "manager") -> ReplyKeyboardBuilder:
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="рџ†• РЎРѕР·РґР°С‚СЊ РЅРѕРІСѓСЋ Р·Р°РєСѓРїРєСѓ"))
    builder.row(
        KeyboardButton(text="рџ“¦ РЈРїСЂР°РІР»РµРЅРёРµ С‚РѕРІР°СЂР°РјРё"),
        KeyboardButton(text="рџљЄ РЈРїСЂР°РІР»РµРЅРёРµ Р·Р°РєСѓРїРєРѕР№"),
    )
    builder.row(
        KeyboardButton(text="рџ‘Ґ РЈРїСЂР°РІР»РµРЅРёРµ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏРјРё"),
        KeyboardButton(text="рџ“‹ Р’С‹РґР°С‡Р° Р·Р°РєР°Р·РѕРІ"),
    )
    builder.row(
        KeyboardButton(text="рџљљ РќР°СЃС‚СЂРѕР№РєРё РґРѕСЃС‚Р°РІРєРё"),
        KeyboardButton(text="рџЋџ РџСЂРѕРјРѕРєРѕРґС‹"),
    )
    builder.row(
        KeyboardButton(text="рџ’і РЎРїРѕСЃРѕР±С‹ РѕРїР»Р°С‚С‹"),
        KeyboardButton(text="рџ‘Ґ Р РµС„РµСЂР°Р»СЊРЅР°СЏ СЃРёСЃС‚РµРјР°"),
    )
    builder.row(
        KeyboardButton(text="рџ“Љ РћС‚С‡С‘С‚С‹"),
        KeyboardButton(text="рџ“ў РњР°СЃСЃРѕРІР°СЏ СЂР°СЃСЃС‹Р»РєР°"),
    )
    builder.row(
        KeyboardButton(text="вљ™ РќР°СЃС‚СЂРѕР№РєРё Р±РѕС‚Р°"),
    )
    if role == "super":
        builder.row(
            KeyboardButton(text="рџ‘¤ РЈРїСЂР°РІР»РµРЅРёРµ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР°РјРё"),
        )
    builder.row(
        KeyboardButton(text="рџ“‹ РђСѓРґРёС‚ РёР·РјРµРЅРµРЅРёР№"),
        KeyboardButton(text="рџ”™ РќР°Р·Р°Рґ РІ РіР»Р°РІРЅРѕРµ РјРµРЅСЋ"),
    )
    return builder


def get_purchase_management_keyboard(current_status: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if current_status == "announced":
        builder.button(text="рџ”“ РћС‚РєСЂС‹С‚СЊ Р·Р°РєСѓРїРєСѓ", callback_data="purchase:open")
    elif current_status == "open":
        builder.button(text="рџ”’ Р—Р°РєСЂС‹С‚СЊ Р·Р°РєСѓРїРєСѓ", callback_data="purchase:close")
    elif current_status == "closed":
        builder.button(text="вњ… РџРѕРґС‚РІРµСЂРґРёС‚СЊ Р·Р°РєР°Р·С‹", callback_data="purchase:confirm_all")
        builder.button(text="рџЏЃ Р—Р°РІРµСЂС€РёС‚СЊ Р·Р°РєСѓРїРєСѓ", callback_data="purchase:finish")
    builder.button(text="рџ“ў РћР±СЉСЏРІРёС‚СЊ Р·Р°РєСѓРїРєСѓ", callback_data="purchase:announce")
    builder.adjust(1)
    return builder.as_markup()


def get_product_management_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="вћ• Р”РѕР±Р°РІРёС‚СЊ С‚РѕРІР°СЂ", callback_data="product:add")
    builder.button(text="рџ“ќ Р РµРґР°РєС‚РёСЂРѕРІР°С‚СЊ С‚РѕРІР°СЂ", callback_data="product:edit_list")
    builder.button(text="вќЊ РЈРґР°Р»РёС‚СЊ С‚РѕРІР°СЂ", callback_data="product:delete_list")
    builder.adjust(1)
    return builder.as_markup()


def get_user_management_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“Љ РљР°С‚РµРіРѕСЂРёРё РїРѕР»СЊР·РѕРІР°С‚РµР»РµР№", callback_data="users:categories")
    builder.button(text="рџљљ РќР°Р·РЅР°С‡РёС‚СЊ РєР°С‚РµРіРѕСЂРёСЋ", callback_data="delivery:assign")
    builder.button(text="вњЏпёЏ Р РµРґР°РєС‚РёСЂРѕРІР°С‚СЊ Р·Р°РєР°Р·", callback_data="users:edit_order")
    builder.button(text="рџљ« Р—Р°Р±Р»РѕРєРёСЂРѕРІР°С‚СЊ", callback_data="users:block")
    builder.button(text="рџ”“ Р Р°Р·Р±Р»РѕРєРёСЂРѕРІР°С‚СЊ", callback_data="users:unblock")
    builder.adjust(1)
    return builder.as_markup()


def get_issuance_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“‹ РЎРїРёСЃРѕРє Рє РІС‹РґР°С‡Рµ", callback_data="issue:list")
    builder.button(text="вњ… РћС‚РјРµС‚РёС‚СЊ РІС‹РґР°С‡Сѓ", callback_data="issue:mark_issued")
    builder.button(text="вљ пёЏ Р§Р°СЃС‚РёС‡РЅР°СЏ РІС‹РґР°С‡Р°", callback_data="issue:partial")
    builder.button(text="вќЊ РќРµ Р·Р°Р±СЂР°Р»", callback_data="issue:not_received")
    builder.adjust(1)
    return builder.as_markup()


def get_delivery_settings_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“Љ РљР°С‚РµРіРѕСЂРёРё РіСЂР°Р¶РґР°РЅ", callback_data="delivery:categories")
    builder.button(text="рџљљ РќР°Р·РЅР°С‡РёС‚СЊ РєР°С‚РµРіРѕСЂРёСЋ", callback_data="delivery:assign")
    builder.button(text="рџ“Ќ РџСѓРЅРєС‚С‹ РІС‹РґР°С‡Рё", callback_data="delivery:pickup_points")
    builder.button(text="рџ“‹ РЎРїРёСЃРѕРє РїРѕ РєР°С‚РµРіРѕСЂРёСЏРј", callback_data="delivery:list")
    builder.button(text="рџ“Љ РћС‚С‡С‘С‚ РїРѕ РґРѕСЃС‚Р°РІРєРµ", callback_data="delivery:report")
    builder.adjust(1)
    return builder.as_markup()


def get_promo_management_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџљљ РџСЂРѕРјРѕРєРѕРґС‹ РЅР° РґРѕСЃС‚Р°РІРєСѓ", callback_data="promo:delivery")
    builder.button(text="рџ“¦ РџСЂРѕРјРѕРєРѕРґС‹ РЅР° С‚РѕРІР°СЂС‹", callback_data="promo:products")
    builder.button(text="вћ• РЎРѕР·РґР°С‚СЊ РїСЂРѕРјРѕРєРѕРґ", callback_data="promo:create")
    builder.button(text="рџ“Љ РћС‚С‡С‘С‚", callback_data="promo:report")
    builder.adjust(1)
    return builder.as_markup()


def get_reports_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ‘¤ РџРѕ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏРј", callback_data="report:users")
    builder.button(text="рџ“¦ РџРѕ С‚РѕРІР°СЂР°Рј", callback_data="report:products")
    builder.button(text="рџљљ РџРѕ РґРѕСЃС‚Р°РІРєРµ", callback_data="report:delivery")
    builder.button(text="рџЋџ РџРѕ РїСЂРѕРјРѕРєРѕРґР°Рј", callback_data="report:promo")
    builder.button(text="рџ’і РџРѕ РѕРїР»Р°С‚Рµ", callback_data="report:payment")
    builder.button(text="рџ‘Ґ РџРѕ РєР°С‚РµРіРѕСЂРёСЏРј", callback_data="report:categories")
    builder.button(text="рџ’° Р¤РёРЅР°РЅСЃРѕРІС‹Р№", callback_data="report:financial")
    builder.button(text="вќЊ РџРѕ РЅРµРІС‹РґР°РЅРЅС‹Рј", callback_data="report:undelivered")
    builder.button(text="рџ’і РџРѕ РїРѕРґРїРёСЃРєР°Рј", callback_data="report:subscriptions")
    builder.adjust(2)
    return builder.as_markup()


def get_export_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“„ РўРµРєСЃС‚", callback_data="export:text")
    builder.button(text="рџ“Љ CSV", callback_data="export:csv")
    builder.button(text="рџ“— Excel", callback_data="export:excel")
    builder.adjust(3)
    return builder.as_markup()


def get_mailing_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ‘Ґ Р’СЃРµРј СѓС‡Р°СЃС‚РЅРёРєР°Рј", callback_data="mail:all")
    builder.button(text="рџ“Љ РџРѕ РєР°С‚РµРіРѕСЂРёСЏРј", callback_data="mail:category")
    builder.button(text="рџ“‹ РџРѕ СЃС‚Р°С‚СѓСЃСѓ Р·Р°РєР°Р·Р°", callback_data="mail:status")
    builder.button(text="рџ“ќ РР· С€Р°Р±Р»РѕРЅР°", callback_data="mail:template")
    builder.adjust(1)
    return builder.as_markup()


def get_bot_settings_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“Џ РњРёРЅ. СЃСѓРјРјР° Р·Р°РєР°Р·Р°", callback_data="settings:min_order")
    builder.button(text="рџ“Џ РњРёРЅ. РєРѕР»РёС‡РµСЃС‚РІРѕ", callback_data="settings:min_qty")
    builder.button(text="рџ’і РџРѕРґРїРёСЃРєРё (РІРєР»/РІС‹РєР»)", callback_data="settings:subscription")
    builder.button(text="рџ“Ќ РђРґСЂРµСЃ РІС‹РґР°С‡Рё", callback_data="settings:pickup_address")
    builder.button(text="вЏ° Р’СЂРµРјСЏ РІС‹РґР°С‡Рё", callback_data="settings:pickup_time")
    builder.adjust(1)
    return builder.as_markup()


def get_audit_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ”„ РћР±РЅРѕРІРёС‚СЊ", callback_data="audit:refresh")
    builder.adjust(1)
    return builder.as_markup()


def get_admin_management_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“‹ РЎРїРёСЃРѕРє Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРІ", callback_data="admins:list")
    builder.button(text="вћ• РќР°Р·РЅР°С‡РёС‚СЊ Р°РґРјРёРЅР°", callback_data="admins:add")
    builder.button(text="вњЏпёЏ РР·РјРµРЅРёС‚СЊ СЂРѕР»СЊ", callback_data="admins:edit")
    builder.button(text="вќЊ РЎРЅСЏС‚СЊ Р°РґРјРёРЅР°", callback_data="admins:remove")
    builder.adjust(1)
    return builder.as_markup()

