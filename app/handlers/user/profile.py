from __future__ import annotations

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    User, UserCategory, Referral, ReferralStatus, UserBalance,
    Order, OrderItem, OrderStatus, Purchase, PurchaseStatus, Cart, Product,
)
from app.keyboards.user import get_profile_keyboard, get_profile_docs_keyboard
from app.keyboards.common import get_yes_no_keyboard
from app.services.delivery import get_all_categories, get_user_category, calculate_delivery, set_user_category
from app.services.admin_roles import is_manager_or_super
from app.services.referral import get_referral_stats
from app.services.purchase import get_current_purchase
from app.utils.helpers import format_price

router = Router()


@router.message(F.text == "рџ‘¤ РњРѕР№ РїСЂРѕС„РёР»СЊ")
async def show_profile(message: Message, user: User, session: AsyncSession):
    category = await get_user_category(session, user.id)
    cat_name = category.name if category else "РќРµ СѓРєР°Р·Р°РЅР°"
    delivery_price = (
        await calculate_delivery(category, 0) if category else 0
    )

    ref_stats = await get_referral_stats(session, user.id)
    balance = await session.execute(
        select(UserBalance).where(UserBalance.user_id == user.id)
    )
    bal = balance.scalar_one_or_none()

    delivery_labels = {
        "courier": "рџљљ Р”РѕСЃС‚Р°РІРєР° РєСѓСЂСЊРµСЂРѕРј",
        "pickup": "рџЏ  РЎР°РјРѕРІС‹РІРѕР·",
        "pickup_point": "рџ“Ќ РџСѓРЅРєС‚ РІС‹РґР°С‡Рё",
    }
    dt = delivery_labels.get(
        user.delivery_type.value if user.delivery_type else "courier",
        "РќРµ СѓРєР°Р·Р°РЅ",
    )
    agreement = (
        f"вњ… РџСЂРёРЅСЏС‚Рѕ ({user.agreement_date.strftime('%d.%m.%Y')})"
        if user.agreement_accepted
        else "вќЊ РќРµ РїСЂРёРЅСЏС‚Рѕ"
    )

    text = (
        f"рџ‘¤ Р’Р°С€ РїСЂРѕС„РёР»СЊ:\n\n"
        f"РРјСЏ: {user.name or 'РќРµ СѓРєР°Р·Р°РЅРѕ'}\n"
        f"РўРµР»РµС„РѕРЅ: {user.phone or 'РќРµ СѓРєР°Р·Р°РЅ'}\n"
        f"РђРґСЂРµСЃ: {user.address or 'РќРµ СѓРєР°Р·Р°РЅ'}\n"
        f"РўРёРї РїРѕР»СѓС‡РµРЅРёСЏ: {dt}\n"
        f"РљР°С‚РµРіРѕСЂРёСЏ: {cat_name}\n"
        f"РЎС‚РѕРёРјРѕСЃС‚СЊ РґРѕСЃС‚Р°РІРєРё: {format_price(delivery_price)}\n"
        f"РџСЂРёРіР»Р°С€РµРЅРѕ РґСЂСѓР·РµР№: {ref_stats['total']}\n"
        f"Р‘Р°Р»Р°РЅСЃ Р±Р°Р»Р»РѕРІ: {format_price(bal.points_balance if bal else 0)}\n"
        f"РЎРѕРіР»Р°СЃРёРµ СЃ РїСЂР°РІРёР»Р°РјРё: {agreement}"
    )

    await message.answer(text, reply_markup=get_profile_keyboard())


@router.callback_query(F.data == "profile:change_category")
async def change_category_request(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    categories = await get_all_categories(session)
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"profile:set_cat:{cat.id}")
    builder.adjust(1)
    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ РЅРѕРІСѓСЋ РєР°С‚РµРіРѕСЂРёСЋ:", reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("profile:set_cat:"))
async def set_category_request(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    cat_id = int(callback.data.split(":")[2])
    category = await session.get(UserCategory, cat_id)
    if not category:
        await callback.answer("РљР°С‚РµРіРѕСЂРёСЏ РЅРµ РЅР°Р№РґРµРЅР°")
        return

    admins = await session.execute(
        select(User).where(User.is_admin == True)
    )
    bot = callback.bot
    for admin in admins.scalars().all():
        try:
            await bot.send_message(
                admin.telegram_id,
                f"рџ‘¤ РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ @{user.username or user.name} "
                f"Р·Р°РїСЂРѕСЃРёР» РєР°С‚РµРіРѕСЂРёСЋ В«{category.name}В».\n\n"
                f"РџРѕРґС‚РІРµСЂРґРёС‚СЊ?",
                reply_markup=get_yes_no_keyboard(
                    f"admin:approve_cat:{user.id}:{cat_id}"
                ),
            )
        except Exception:
            pass

    await callback.message.edit_text(
        "вњ… Р—Р°РїСЂРѕСЃ РЅР° РёР·РјРµРЅРµРЅРёРµ РєР°С‚РµРіРѕСЂРёРё РѕС‚РїСЂР°РІР»РµРЅ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂСѓ."
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:approve_cat:"))
async def approve_category(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin or not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°")
        return
    parts = callback.data.split(":")
    action = parts[1]
    target_user_id = int(parts[2])
    cat_id = int(parts[3])

    if action == "approve":
        await set_user_category(session, target_user_id, cat_id)
        target_user = await session.get(User, target_user_id)
        category = await session.get(UserCategory, cat_id)
        await callback.message.edit_text(
            f"вњ… РљР°С‚РµРіРѕСЂРёСЏ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ {target_user.name} РёР·РјРµРЅРµРЅР° РЅР° В«{category.name}В»."
        )
        bot = callback.bot
        try:
            await bot.send_message(
                target_user.telegram_id,
                f"вњ… Р’Р°С€Р° РєР°С‚РµРіРѕСЂРёСЏ РёР·РјРµРЅРµРЅР° РЅР° В«{category.name}В»."
            )
        except Exception:
            pass
    await callback.answer()


@router.callback_query(F.data == "profile:order_history")
async def order_history(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    orders = await session.execute(
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(10)
    )
    lines = ["рџ“њ РСЃС‚РѕСЂРёСЏ Р·Р°РєР°Р·РѕРІ (РїРѕСЃР»РµРґРЅРёРµ 10):\n"]
    for o in orders.scalars().all():
        purchase = await session.get(Purchase, o.purchase_id)
        pname = purchase.name if purchase else f"#{o.purchase_id}"
        status_label = {
            OrderStatus.created: "СЃРѕР·РґР°РЅ",
            OrderStatus.confirmed: "РїРѕРґС‚РІРµСЂР¶РґС‘РЅ",
            OrderStatus.paid: "РѕРїР»Р°С‡РµРЅ",
            OrderStatus.ready_for_pickup: "Рє РІС‹РґР°С‡Рµ",
            OrderStatus.issued: "вњ… РІС‹РґР°РЅ",
            OrderStatus.cancelled: "вќЊ РѕС‚РјРµРЅС‘РЅ",
        }.get(o.status, o.status.value)
        lines.append(
            f"- {pname} вЂ” {format_price(o.total)} вЂ” {status_label}"
        )

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="рџ”„ РџРѕРІС‚РѕСЂРёС‚СЊ РїСЂРѕС€Р»С‹Р№ Р·Р°РєР°Р·", callback_data="profile:repeat_order")
    builder.button(text="рџ”™ РќР°Р·Р°Рґ", callback_data="profile:back")

    await callback.message.edit_text(
        "\n".join(lines) if len(lines) > 1 else "РќРµС‚ Р·Р°РєР°Р·РѕРІ.",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data == "profile:repeat_order")
async def repeat_last_order(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    last_order = await session.execute(
        select(Order)
        .where(Order.user_id == user.id, Order.status == OrderStatus.issued)
        .order_by(Order.created_at.desc())
        .limit(1)
    )
    order = last_order.scalar_one_or_none()
    if not order:
        await callback.answer("РќРµС‚ Р·Р°РІРµСЂС€С‘РЅРЅС‹С… Р·Р°РєР°Р·РѕРІ РґР»СЏ РїРѕРІС‚РѕСЂРµРЅРёСЏ")
        return

    purchase = await get_current_purchase(session)
    if not purchase or purchase.status != PurchaseStatus.open:
        await callback.answer("Р—Р°РєСѓРїРєР° Р·Р°РєСЂС‹С‚Р° РґР»СЏ Р·Р°РєР°Р·РѕРІ")
        return

    items = await session.execute(
        select(OrderItem).where(OrderItem.order_id == order.id)
    )
    added = 0
    for item in items.scalars().all():
        product = await session.get(Product, item.product_id)
        if product and product.active and not product.is_deleted:
            from app.services.cart import add_to_cart
            try:
                await add_to_cart(
                    session, user.id, purchase.id, product.id, item.quantity
                )
                added += 1
            except Exception:
                pass

    await callback.message.edit_text(
        f"вњ… Р”РѕР±Р°РІР»РµРЅРѕ {added} РїРѕР·РёС†РёР№ РІ РєРѕСЂР·РёРЅСѓ."
    )
    await callback.answer()


@router.callback_query(F.data == "profile:docs")
async def profile_docs(callback: CallbackQuery):
    await callback.message.edit_text(
        "рџ“„ Р®СЂРёРґРёС‡РµСЃРєРёРµ РґРѕРєСѓРјРµРЅС‚С‹:",
        reply_markup=get_profile_docs_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "profile:back")
async def profile_back(callback: CallbackQuery, user: User, session: AsyncSession):
    category = await get_user_category(session, user.id)
    cat_name = category.name if category else "РќРµ СѓРєР°Р·Р°РЅР°"
    delivery_price = (
        await calculate_delivery(category, 0) if category else 0
    )
    ref_stats = await get_referral_stats(session, user.id)
    balance = await session.execute(
        select(UserBalance).where(UserBalance.user_id == user.id)
    )
    bal = balance.scalar_one_or_none()

    text = (
        f"рџ‘¤ Р’Р°С€ РїСЂРѕС„РёР»СЊ:\n\n"
        f"РРјСЏ: {user.name or 'РќРµ СѓРєР°Р·Р°РЅРѕ'}\n"
        f"РўРµР»РµС„РѕРЅ: {user.phone or 'РќРµ СѓРєР°Р·Р°РЅ'}\n"
        f"РљР°С‚РµРіРѕСЂРёСЏ: {cat_name}\n"
        f"Р”РѕСЃС‚Р°РІРєР°: {format_price(delivery_price)}\n"
        f"РџСЂРёРіР»Р°С€РµРЅРѕ: {ref_stats['total']}\n"
        f"Р‘Р°Р»Р»С‹: {format_price(bal.points_balance if bal else 0)}"
    )
    await callback.message.edit_text(
        text, reply_markup=get_profile_keyboard()
    )
    await callback.answer()

