from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder, KeyboardButton

from app.database.models import Cart, Product, PaymentMethod


def get_main_user_keyboard(is_admin: bool = False) -> ReplyKeyboardBuilder:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="рџ“¦ РўРѕРІР°СЂС‹"),
        KeyboardButton(text="рџ›’ РњРѕР№ Р·Р°РєР°Р·"),
    )
    builder.row(
        KeyboardButton(text="рџ‘¤ РњРѕР№ РїСЂРѕС„РёР»СЊ"),
        KeyboardButton(text="рџ’і РњРѕСЏ РїРѕРґРїРёСЃРєР°"),
    )
    builder.row(
        KeyboardButton(text="рџ‘Ґ РџСЂРёРіР»Р°СЃРёС‚СЊ РґСЂСѓР·РµР№"),
        KeyboardButton(text="в„№ РџРѕРјРѕС‰СЊ"),
    )
    if is_admin:
        builder.row(KeyboardButton(text="вљ™ РђРґРјРёРЅ-РїР°РЅРµР»СЊ"))
    return builder


def get_cart_keyboard(cart_items: list[Cart]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in cart_items:
        product = item.product
        name = product.name if product else "РўРѕРІР°СЂ"
        unit = product.unit if product else "С€С‚"
        builder.button(
            text=f"вњЏ {name} вЂ” {item.quantity} {unit}",
            callback_data=f"cart:edit:{item.id}",
        )
    builder.button(text="рџ—‘ РћС‡РёСЃС‚РёС‚СЊ Р·Р°РєР°Р·", callback_data="cart:clear")
    builder.button(text="рџЋџ Р’РІРµСЃС‚Рё РїСЂРѕРјРѕРєРѕРґ", callback_data="cart:promo")
    builder.button(text="рџ’і РћС„РѕСЂРјРёС‚СЊ Р·Р°РєР°Р·", callback_data="cart:checkout")
    builder.adjust(1)
    return builder.as_markup()


def get_cart_item_edit_keyboard(cart_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="рџ“ќ РР·РјРµРЅРёС‚СЊ РєРѕР»РёС‡РµСЃС‚РІРѕ",
        callback_data=f"cart:edit_qty:{cart_id}",
    )
    builder.button(text="рџ—‘ РЈРґР°Р»РёС‚СЊ", callback_data=f"cart:remove:{cart_id}")
    builder.button(text="вќЊ РћС‚РјРµРЅРёС‚СЊ РІРµСЃСЊ Р·Р°РєР°Р·", callback_data="cart:cancel_order")
    builder.button(text="рџ”™ РќР°Р·Р°Рґ", callback_data="cart:view")
    builder.adjust(1)
    return builder.as_markup()


def get_payment_methods_keyboard(methods: list[PaymentMethod]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for method in methods:
        builder.button(
            text=method.name, callback_data=f"payment:select:{method.id}"
        )
    builder.adjust(1)
    return builder.as_markup()


def get_profile_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“ќ Р—Р°РїСЂРѕСЃРёС‚СЊ РёР·РјРµРЅРµРЅРёРµ РєР°С‚РµРіРѕСЂРёРё", callback_data="profile:change_category")
    builder.button(text="рџ“њ РСЃС‚РѕСЂРёСЏ Р·Р°РєР°Р·РѕРІ", callback_data="profile:order_history")
    builder.button(text="рџ”„ РџРѕРІС‚РѕСЂРёС‚СЊ РїСЂРѕС€Р»С‹Р№ Р·Р°РєР°Р·", callback_data="profile:repeat_order")
    builder.button(text="рџ“„ Р®СЂРёРґРёС‡РµСЃРєРёРµ РґРѕРєСѓРјРµРЅС‚С‹", callback_data="profile:docs")
    builder.button(text="рџ—‘ РЈРґР°Р»РёС‚СЊ РјРѕР№ Р°РєРєР°СѓРЅС‚", callback_data="profile:delete_me")
    builder.button(text="рџљ« РћС‚РѕР·РІР°С‚СЊ СЃРѕРіР»Р°СЃРёРµ", callback_data="profile:withdraw")
    builder.adjust(1)
    return builder.as_markup()


def get_referral_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ”— РџРѕРґРµР»РёС‚СЊСЃСЏ СЃСЃС‹Р»РєРѕР№", callback_data="referral:share")
    builder.button(text="рџ“Љ РЎС‚Р°С‚РёСЃС‚РёРєР°", callback_data="referral:stats")
    builder.adjust(1)
    return builder.as_markup()


def get_profile_docs_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“„ РџРѕР»РёС‚РёРєР° РєРѕРЅС„РёРґРµРЅС†РёР°Р»СЊРЅРѕСЃС‚Рё", callback_data="docs:policy")
    builder.button(text="рџ“„ РџРѕР»СЊР·РѕРІР°С‚РµР»СЊСЃРєРѕРµ СЃРѕРіР»Р°С€РµРЅРёРµ", callback_data="docs:terms")
    builder.adjust(1)
    return builder.as_markup()

