from __future__ import annotations

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def get_main_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="рџ“¦ РўРѕРІР°СЂС‹"),
        KeyboardButton(text="рџ›’ РњРѕР№ Р·Р°РєР°Р·"),
    )
    builder.row(
        KeyboardButton(text="рџ‘¤ РњРѕР№ РїСЂРѕС„РёР»СЊ"),
        KeyboardButton(text="рџ‘Ґ РџСЂРёРіР»Р°СЃРёС‚СЊ РґСЂСѓР·РµР№"),
    )
    builder.row(KeyboardButton(text="в„№ РџРѕРјРѕС‰СЊ"))
    if is_admin:
        builder.row(KeyboardButton(text="вљ™ РђРґРјРёРЅ-РїР°РЅРµР»СЊ"))
    return builder.as_markup(resize_keyboard=True)


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="вќЊ РћС‚РјРµРЅРёС‚СЊ"))
    return builder.as_markup(resize_keyboard=True)


def get_yes_no_keyboard(callback_prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="вњ” Р”Р°", callback_data=f"{callback_prefix}:yes"
        ),
        InlineKeyboardButton(
            text="вњ– РќРµС‚", callback_data=f"{callback_prefix}:no"
        ),
    )
    return builder.as_markup()


def get_quantity_keyboard(callback_prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    quantities = ["0.5", "1", "2", "3", "5"]
    buttons = [
        InlineKeyboardButton(text=q, callback_data=f"{callback_prefix}:{q}")
        for q in quantities
    ]
    builder.row(*buttons[:3])
    builder.row(*buttons[3:])
    builder.row(
        InlineKeyboardButton(
            text="вњЏ Р”СЂСѓРіРѕРµ", callback_data=f"{callback_prefix}:other"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="вќЊ РћС‚РјРµРЅР°", callback_data=f"{callback_prefix}:cancel"
        )
    )
    return builder.as_markup()


def get_pagination_keyboard(
    prefix: str, page: int, total_pages: int
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if page > 0:
        builder.button(text="в—Ђ РќР°Р·Р°Рґ", callback_data=f"{prefix}:page:{page - 1}")
    if page < total_pages - 1:
        builder.button(text="Р’РїРµСЂС‘Рґ в–¶", callback_data=f"{prefix}:page:{page + 1}")
    builder.adjust(2)
    return builder.as_markup()

