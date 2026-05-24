from __future__ import annotations

from decimal import Decimal

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product, Purchase, PurchaseStatus, Cart, User
from app.keyboards.common import get_quantity_keyboard
from app.services.cart import add_to_cart
from app.services.purchase import get_current_purchase
from app.states.admin_states import CustomQuantityState
from app.utils.helpers import format_price, parse_decimal

router = Router()
ITEMS_PER_PAGE = 10


@router.message(F.text == "рџ“¦ РўРѕРІР°СЂС‹")
async def show_products(
    message: Message, user: User, session: AsyncSession
):
    purchase = await get_current_purchase(session)
    if not purchase or purchase.status != PurchaseStatus.open:
        await message.answer(
            "Р—Р°РєР°Р·С‹ РІСЂРµРјРµРЅРЅРѕ РЅРµ РїСЂРёРЅРёРјР°СЋС‚СЃСЏ. Р—Р°РєСѓРїРєР° РµС‰С‘ РЅРµ РѕС‚РєСЂС‹С‚Р°."
        )
        return

    count = await session.execute(
        select(func.count(Product.id)).where(
            Product.purchase_id == purchase.id,
            Product.active == True,
            Product.is_deleted == False,
        )
    )
    total = count.scalar() or 0
    total_pages = max(1, (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)

    await show_products_page(message, session, purchase, 0, total_pages)


async def show_products_page(
    message_or_call,
    session: AsyncSession,
    purchase: Purchase,
    page: int,
    total_pages: int,
):
    offset = page * ITEMS_PER_PAGE
    result = await session.execute(
        select(Product).where(
            Product.purchase_id == purchase.id,
            Product.active == True,
            Product.is_deleted == False,
        )
        .offset(offset)
        .limit(ITEMS_PER_PAGE)
    )
    products = result.scalars().all()

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    for p in products:
        photo_indicator = "рџ–ј " if p.photo_file_id else ""
        unit_price = f"{format_price(p.price)}/{p.unit}"
        builder.button(
            text=f"{photo_indicator}{p.name} вЂ” {unit_price}",
            callback_data=f"prod:view:{p.id}",
        )

    if total_pages > 1:
        nav_row = []
        if page > 0:
            nav_row.append(
                InlineKeyboardButton(
                    text="в—Ђ РќР°Р·Р°Рґ",
                    callback_data=f"prod:page:{page - 1}",
                )
            )
        if page < total_pages - 1:
            nav_row.append(
                InlineKeyboardButton(
                    text="Р’РїРµСЂС‘Рґ в–¶",
                    callback_data=f"prod:page:{page + 1}",
                )
            )
        if nav_row:
            builder.row(*nav_row)

    builder.adjust(1)

    text = f"рџ“¦ РўРѕРІР°СЂС‹ (СЃС‚СЂ. {page + 1}/{total_pages}):"

    if isinstance(message_or_call, Message):
        await message_or_call.answer(
            text, reply_markup=builder.as_markup()
        )
    else:
        await message_or_call.message.edit_text(
            text, reply_markup=builder.as_markup()
        )


from aiogram.types import InlineKeyboardButton


@router.callback_query(F.data.startswith("prod:page:"))
async def products_page(callback: CallbackQuery, session: AsyncSession):
    page = int(callback.data.split(":")[2])
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё")
        return

    count = await session.execute(
        select(func.count(Product.id)).where(
            Product.purchase_id == purchase.id,
            Product.active == True,
            Product.is_deleted == False,
        )
    )
    total = count.scalar() or 0
    total_pages = max(1, (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)

    await show_products_page(callback, session, purchase, page, total_pages)
    await callback.answer()


@router.callback_query(F.data.startswith("prod:view:"))
async def view_product(
    callback: CallbackQuery, session: AsyncSession
):
    product_id = int(callback.data.split(":")[2])
    product = await session.get(Product, product_id)
    if not product:
        await callback.answer("РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ")
        return

    text = (
        f"рџ“¦ {product.name}\n"
        f"Р¦РµРЅР°: {format_price(product.price)}/{product.unit}\n"
        f"{'рџ–ј Р¤РѕС‚Рѕ РїСЂРёР»РѕР¶РµРЅРѕ' if product.photo_file_id else 'рџљ« РќРµС‚ С„РѕС‚Рѕ'}"
    )

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(
        text="рџ›’ Р—Р°РєР°Р·Р°С‚СЊ",
        callback_data=f"prod:order:{product.id}",
    )
    builder.button(text="рџ”™ РќР°Р·Р°Рґ", callback_data="prod:back")

    if product.photo_file_id:
        await callback.message.answer_photo(
            product.photo_file_id,
            caption=text,
            reply_markup=builder.as_markup(),
        )
    else:
        await callback.message.edit_text(
            text, reply_markup=builder.as_markup()
        )

    await callback.answer()


@router.callback_query(F.data == "prod:back")
async def back_to_products(callback: CallbackQuery, session: AsyncSession):
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer()
        return

    count = await session.execute(
        select(func.count(Product.id)).where(
            Product.purchase_id == purchase.id,
            Product.active == True,
            Product.is_deleted == False,
        )
    )
    total = count.scalar() or 0
    total_pages = max(1, (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)

    await show_products_page(callback, session, purchase, 0, total_pages)
    await callback.answer()


@router.callback_query(F.data.startswith("prod:order:"))
async def order_product(
    callback: CallbackQuery,
    session: AsyncSession,
    user: User,
    state: FSMContext,
):
    product_id = int(callback.data.split(":")[2])
    product = await session.get(Product, product_id)
    if not product:
        await callback.answer("РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ")
        return

    await state.update_data(
        order_product_id=product_id, order_product_name=product.name
    )

    await callback.message.edit_text(
        f"Р’С‹ РІС‹Р±СЂР°Р»Рё: {product.name}\n"
        f"Р¦РµРЅР°: {format_price(product.price)}/{product.unit}\n\n"
        f"Р’С‹Р±РµСЂРёС‚Рµ РєРѕР»РёС‡РµСЃС‚РІРѕ:",
        reply_markup=get_quantity_keyboard(f"qty:{product_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("qty:"))
async def select_quantity(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    user: User,
):
    parts = callback.data.split(":")
    product_id = int(parts[1])
    qty_str = parts[2]

    if qty_str == "other":
        await state.set_state(CustomQuantityState.waiting_for_quantity)
        await state.update_data(custom_product_id=product_id)
        await callback.message.edit_text(
            "Р’РІРµРґРёС‚Рµ РєРѕР»РёС‡РµСЃС‚РІРѕ (С‡РёСЃР»Рѕ):"
        )
        await callback.answer()
        return

    if qty_str == "cancel":
        await state.clear()
        await callback.message.edit_text("вќЊ РћС‚РјРµРЅРµРЅРѕ")
        await callback.answer()
        return

    try:
        quantity = Decimal(qty_str)
    except (ValueError, ArithmeticError):
        await callback.answer("РќРµРєРѕСЂСЂРµРєС‚РЅРѕРµ РєРѕР»РёС‡РµСЃС‚РІРѕ")
        return

    await add_to_cart_flow(callback, session, user, product_id, quantity, state)


@router.message(CustomQuantityState.waiting_for_quantity)
async def custom_quantity(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    user: User,
):
    data = await state.get_data()
    product_id = data.get("custom_product_id")
    qty = parse_decimal(message.text)

    if qty is None or qty <= 0:
        await message.answer("Р’РІРµРґРёС‚Рµ РїРѕР»РѕР¶РёС‚РµР»СЊРЅРѕРµ С‡РёСЃР»Рѕ.")
        return

    from aiogram.types import CallbackQuery as CQ

    await add_to_cart_flow(
        message, session, user, product_id, qty, state
    )


async def add_to_cart_flow(
    event,
    session: AsyncSession,
    user: User,
    product_id: int,
    quantity: Decimal,
    state: FSMContext,
):
    purchase = await get_current_purchase(session)
    if not purchase or purchase.status != PurchaseStatus.open:
        text = "Р—Р°РєСѓРїРєР° Р·Р°РєСЂС‹С‚Р° РґР»СЏ Р·Р°РєР°Р·РѕРІ."
        if hasattr(event, "edit_text"):
            await event.edit_text(text)
        else:
            await event.answer(text)
        return

    product = await session.get(Product, product_id)
    if not product:
        text = "РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ."
        if hasattr(event, "edit_text"):
            await event.edit_text(text)
        else:
            await event.answer(text)
        return

    total = (quantity * product.price).quantize(Decimal("0.01"))

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(
        text="вњ” Р”РѕР±Р°РІРёС‚СЊ",
        callback_data=f"add:confirm:{product_id}:{quantity}",
    )
    builder.button(
        text="вњ– РћС‚РјРµРЅР°",
        callback_data=f"add:cancel:{product_id}",
    )

    text = (
        f"Р’С‹ РІС‹Р±СЂР°Р»Рё: {quantity} {product.unit} {product.name}\n"
        f"Р¦РµРЅР°: {format_price(product.price)}/{product.unit}\n"
        f"РС‚РѕРіРѕ: {format_price(total)}\n\n"
        f"Р”РѕР±Р°РІРёС‚СЊ РІ Р·Р°РєР°Р·?"
    )

    if hasattr(event, "edit_text"):
        await event.edit_text(text, reply_markup=builder.as_markup())
    else:
        await event.answer(text, reply_markup=builder.as_markup())

    await state.clear()


@router.callback_query(F.data.startswith("add:confirm:"))
async def confirm_add(
    callback: CallbackQuery,
    session: AsyncSession,
    user: User,
):
    parts = callback.data.split(":")
    product_id = int(parts[2])
    quantity = Decimal(parts[3])

    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё")
        return

    try:
        cart_item, is_new = await add_to_cart(
            session, user.id, purchase.id, product_id, quantity
        )
    except ValueError as e:
        await callback.message.edit_text(f"вќЊ {e}")
        await callback.answer()
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="рџ“¦ Рљ С‚РѕРІР°СЂР°Рј", callback_data="prod:back")
    builder.button(text="рџ›’ РњРѕР№ Р·Р°РєР°Р·", callback_data="cart:view")

    await callback.message.edit_text(
        f"вњ… РўРѕРІР°СЂ РґРѕР±Р°РІР»РµРЅ РІ РІР°С€ Р·Р°РєР°Р·!\n\n"
        f"РҐРѕС‚РёС‚Рµ РїСЂРѕРґРѕР»Р¶РёС‚СЊ?",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("add:cancel:"))
async def cancel_add(callback: CallbackQuery):
    await callback.message.edit_text("вќЊ Р”РѕР±Р°РІР»РµРЅРёРµ РѕС‚РјРµРЅРµРЅРѕ.")
    await callback.answer()

