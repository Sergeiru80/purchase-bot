from __future__ import annotations

from decimal import Decimal

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class CartStates(StatesGroup):
    waiting_for_promo_code = State()

from app.database.models import Cart, User, PromoCode, PaymentMethod, Order, OrderItem
from app.keyboards.user import get_cart_keyboard, get_cart_item_edit_keyboard, get_payment_methods_keyboard
from app.keyboards.common import get_quantity_keyboard
from app.services.cart import (
    get_cart_items,
    get_cart_summary,
    update_cart_quantity,
    remove_from_cart,
    clear_cart,
)
from app.services.purchase import get_current_purchase
from app.services.delivery import get_user_category, calculate_delivery
from app.services.promo import get_active_promo, validate_promo, calculate_promo_discount, apply_promo
from app.services.payment import get_active_payment_methods, calculate_payment_surcharge, calculate_total
from app.services.order import update_order_payment
from app.utils.helpers import format_price, parse_decimal
from app.middleware.rate_limit import RateLimitMiddleware

router = Router()


@router.message(F.text == "рџ›’ РњРѕР№ Р·Р°РєР°Р·")
async def view_cart(message: Message, user: User, session: AsyncSession):
    purchase = await get_current_purchase(session)
    if not purchase:
        await message.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё.")
        return

    items, items_sum = await get_cart_summary(session, user.id, purchase.id)

    if not items:
        await message.answer("рџ›’ Р’Р°С€Р° РєРѕСЂР·РёРЅР° РїСѓСЃС‚Р°.")
        return

    lines = ["рџ›’ Р’Р°С€ Р·Р°РєР°Р·:\n"]
    for item in items:
        product = item.product
        name = product.name if product else "РўРѕРІР°СЂ"
        unit = product.unit if product else "С€С‚"
        lines.append(
            f"- {name} вЂ” {item.quantity} {unit} вЂ” {format_price(item.total_price)}"
        )
    lines.append(f"\nРС‚РѕРіРѕ С‚РѕРІР°СЂРѕРІ: {format_price(items_sum)}")

    await message.answer(
        "\n".join(lines),
        reply_markup=get_cart_keyboard(items),
    )


@router.callback_query(F.data == "cart:view")
async def cart_view_callback(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer()
        return

    items, items_sum = await get_cart_summary(session, user.id, purchase.id)

    if not items:
        await callback.message.edit_text("рџ›’ Р’Р°С€Р° РєРѕСЂР·РёРЅР° РїСѓСЃС‚Р°.")
        await callback.answer()
        return

    lines = ["рџ›’ Р’Р°С€ Р·Р°РєР°Р·:\n"]
    for item in items:
        product = item.product
        name = product.name if product else "РўРѕРІР°СЂ"
        unit = product.unit if product else "С€С‚"
        lines.append(
            f"- {name} вЂ” {item.quantity} {unit} вЂ” {format_price(item.total_price)}"
        )
    lines.append(f"\nРС‚РѕРіРѕ С‚РѕРІР°СЂРѕРІ: {format_price(items_sum)}")

    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=get_cart_keyboard(items),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cart:edit:"))
async def edit_cart_item(
    callback: CallbackQuery, session: AsyncSession
):
    cart_id = int(callback.data.split(":")[2])
    cart_item = await session.get(Cart, cart_id)
    if not cart_item:
        await callback.answer("РџРѕР·РёС†РёСЏ РЅРµ РЅР°Р№РґРµРЅР°")
        return

    product = cart_item.product
    text = (
        f"рџ“ќ {product.name}\n"
        f"РљРѕР»РёС‡РµСЃС‚РІРѕ: {cart_item.quantity} {product.unit}\n"
        f"РЎСѓРјРјР°: {format_price(cart_item.total_price)}"
    )

    await callback.message.edit_text(
        text, reply_markup=get_cart_item_edit_keyboard(cart_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cart:edit_qty:"))
async def edit_cart_quantity(
    callback: CallbackQuery, state: FSMContext
):
    cart_id = int(callback.data.split(":")[2])
    await state.update_data(edit_cart_id=cart_id)
    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ РЅРѕРІРѕРµ РєРѕР»РёС‡РµСЃС‚РІРѕ:",
        reply_markup=get_quantity_keyboard(f"edit_qty:{cart_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_qty:"))
async def update_cart_quantity_confirm(
    callback: CallbackQuery,
    session: AsyncSession,
    state: FSMContext,
):
    parts = callback.data.split(":")
    cart_id = int(parts[1])
    qty_str = parts[2]

    if qty_str == "cancel":
        await callback.message.edit_text("вќЊ РћС‚РјРµРЅРµРЅРѕ")
        await state.clear()
        await callback.answer()
        return

    try:
        qty = Decimal(qty_str)
        await update_cart_quantity(session, cart_id, qty)
        await callback.message.edit_text("вњ… РљРѕР»РёС‡РµСЃС‚РІРѕ РѕР±РЅРѕРІР»РµРЅРѕ.")
    except (ValueError, ArithmeticError):
        await callback.answer("РќРµРєРѕСЂСЂРµРєС‚РЅРѕРµ РєРѕР»РёС‡РµСЃС‚РІРѕ")
        return

    await state.clear()
    await callback.answer()


@router.callback_query(F.data.startswith("cart:remove:"))
async def remove_cart_item(callback: CallbackQuery, session: AsyncSession):
    cart_id = int(callback.data.split(":")[2])
    await remove_from_cart(session, cart_id)
    await callback.message.edit_text("вњ… РџРѕР·РёС†РёСЏ СѓРґР°Р»РµРЅР° РёР· Р·Р°РєР°Р·Р°.")
    await callback.answer()


@router.callback_query(F.data == "cart:clear")
async def clear_cart_handler(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer()
        return

    await clear_cart(session, user.id, purchase.id)
    await callback.message.edit_text("вњ… РљРѕСЂР·РёРЅР° РѕС‡РёС‰РµРЅР°.")
    await callback.answer()


@router.callback_query(F.data == "cart:promo")
async def enter_promo(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CartStates.waiting_for_promo_code)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ РїСЂРѕРјРѕРєРѕРґ (РЅР°РїСЂРёРјРµСЂ, PROMO50):"
    )
    await callback.answer()


@router.message(CartStates.waiting_for_promo_code, F.text)
async def process_promo_code(
    message: Message,
    user: User,
    session: AsyncSession,
    state: FSMContext,
):

    code = message.text.strip().upper()
    promo = await get_active_promo(session, code)

    if not promo:
        await message.answer("вќЊ РџСЂРѕРјРѕРєРѕРґ РЅРµ РЅР°Р№РґРµРЅ РёР»Рё РЅРµ Р°РєС‚РёРІРµРЅ.")
        await state.clear()
        return

    purchase = await get_current_purchase(session)
    if not purchase:
        await message.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё.")
        await state.clear()
        return

    items, items_sum = await get_cart_summary(session, user.id, purchase.id)
    if not items:
        await message.answer("РљРѕСЂР·РёРЅР° РїСѓСЃС‚Р°.")
        await state.clear()
        return

    valid, msg = await validate_promo(session, promo, user, items_sum)
    if not valid:
        await message.answer(f"вќЊ {msg}")
        await state.clear()
        return

    category = await get_user_category(session, user.id)
    delivery_price = (
        await calculate_delivery(category, items_sum)
        if category
        else Decimal("0")
    )

    discount = await calculate_promo_discount(
        session, promo, items_sum, delivery_price, items
    )

    if promo.applies_to in ("delivery",):
        new_delivery = max(Decimal("0"), delivery_price - discount)
        await message.answer(
            f"вњ… РџСЂРѕРјРѕРєРѕРґ РїСЂРёРјРµРЅС‘РЅ!\n"
            f"РЎРєРёРґРєР°: {format_price(discount)}\n"
            f"Р”РѕСЃС‚Р°РІРєР°: {format_price(delivery_price)} в†’ {format_price(new_delivery)}"
        )
    else:
        new_items = max(Decimal("0"), items_sum - discount)
        await message.answer(
            f"вњ… РџСЂРѕРјРѕРєРѕРґ РїСЂРёРјРµРЅС‘РЅ!\n"
            f"РЎРєРёРґРєР° РЅР° С‚РѕРІР°СЂС‹: {format_price(discount)}\n"
            f"РўРѕРІР°СЂС‹: {format_price(items_sum)} в†’ {format_price(new_items)}"
        )

    await state.update_data(
        applied_promo_id=promo.id,
        applied_promo_discount=discount,
    )
    await state.clear()


@router.callback_query(F.data == "cart:checkout")
async def checkout_start(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё")
        return

    items, items_sum = await get_cart_summary(session, user.id, purchase.id)
    if not items:
        await callback.answer("РљРѕСЂР·РёРЅР° РїСѓСЃС‚Р°")
        return

    category = await get_user_category(session, user.id)
    delivery_price = (
        await calculate_delivery(category, items_sum)
        if category
        else Decimal("0")
    )

    methods = await get_active_payment_methods(session)
    if not methods:
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїРЅС‹С… СЃРїРѕСЃРѕР±РѕРІ РѕРїР»Р°С‚С‹")
        return

    text = (
        f"рџ’і РћС„РѕСЂРјР»РµРЅРёРµ Р·Р°РєР°Р·Р°:\n\n"
        f"РўРѕРІР°СЂС‹: {format_price(items_sum)}\n"
        f"Р”РѕСЃС‚Р°РІРєР°: {format_price(delivery_price)}\n\n"
        f"Р’С‹Р±РµСЂРёС‚Рµ СЃРїРѕСЃРѕР± РѕРїР»Р°С‚С‹:"
    )

    await callback.message.edit_text(
        text, reply_markup=get_payment_methods_keyboard(methods)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("payment:select:"))
async def select_payment(
    callback: CallbackQuery,
    user: User,
    session: AsyncSession,
):
    method_id = int(callback.data.split(":")[2])
    method = await session.get(PaymentMethod, method_id)
    if not method:
        await callback.answer("РЎРїРѕСЃРѕР± РЅРµ РЅР°Р№РґРµРЅ")
        return

    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer()
        return

    existing_order = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase.id,
            Order.user_id == user.id,
        )
    )
    order = existing_order.scalar_one_or_none()

    if not order:
        from app.database.models import OrderStatus

        items, items_sum = await get_cart_summary(
            session, user.id, purchase.id
        )
        category = await get_user_category(session, user.id)
        delivery_price = (
            await calculate_delivery(category, items_sum)
            if category
            else Decimal("0")
        )

        order = Order(
            purchase_id=purchase.id,
            user_id=user.id,
            items_sum=items_sum,
            delivery_price=delivery_price,
            total=items_sum + delivery_price,
            status=OrderStatus.created,
        )
        session.add(order)
        await session.flush()

        cart_items = await get_cart_items(session, user.id, purchase.id)
        for ci in cart_items:
            product = ci.product
            oi = OrderItem(
                order_id=order.id,
                product_id=ci.product_id,
                quantity=ci.quantity,
                unit_price=ci.unit_price,
                total_price=ci.total_price,
                product_name=product.name if product else "РўРѕРІР°СЂ",
                unit=product.unit if product else "С€С‚",
            )
            session.add(oi)

    order = await update_order_payment(
        session,
        order,
        method,
        items_discount=Decimal("0"),
        delivery_discount=Decimal("0"),
    )

    text = (
        f"вњ… Р—Р°РєР°Р· РѕС„РѕСЂРјР»РµРЅ!\n\n"
        f"РўРѕРІР°СЂС‹: {format_price(order.items_sum)}\n"
        f"Р”РѕСЃС‚Р°РІРєР°: {format_price(order.delivery_price)}\n"
        f"РЎРїРѕСЃРѕР± РѕРїР»Р°С‚С‹: {method.name}\n"
        f"РќР°РґР±Р°РІРєР°: +{format_price(order.payment_extra)}\n"
        f"РС‚РѕРіРѕ: {format_price(order.total)}"
    )

    await callback.message.edit_text(text)
    await callback.answer()

