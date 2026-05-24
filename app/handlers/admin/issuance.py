from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Order, OrderItem, OrderStatus, User, Purchase
from app.services.purchase import get_current_purchase
from app.utils.helpers import format_price
from app.services.admin_roles import is_manager_or_super

router = Router()


@router.message(F.text == "рџ“‹ Р’С‹РґР°С‡Р° Р·Р°РєР°Р·РѕРІ")
async def issuance_menu(message: Message, user: User):
    if not is_manager_or_super(user):
        return
    from app.keyboards.admin import get_issuance_keyboard
    await message.answer("рџ“‹ Р’С‹РґР°С‡Р° Р·Р°РєР°Р·РѕРІ:", reply_markup=get_issuance_keyboard())


@router.callback_query(F.data == "issue:list")
async def list_issuance(callback: CallbackQuery, user: User, session: AsyncSession):
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°")
        return

    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё")
        return

    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase.id,
            Order.status.in_([OrderStatus.paid, OrderStatus.ready_for_pickup]),
        )
    )
    lines = ["рџ“‹ Р—Р°РєР°Р·С‹ Рє РІС‹РґР°С‡Рµ:\n"]
    for o in orders.scalars().all():
        u = await session.get(User, o.user_id)
        uname = u.name if u else "?"
        lines.append(
            f"- {uname} вЂ” {format_price(o.total)} вЂ” {o.status.value}"
        )

    await callback.message.edit_text(
        "\n".join(lines) if len(lines) > 1 else "РќРµС‚ Р·Р°РєР°Р·РѕРІ Рє РІС‹РґР°С‡Рµ."
    )
    await callback.answer()


@router.callback_query(F.data.startswith("issue:mark_issued"))
async def mark_issued_select(callback: CallbackQuery, user: User, session: AsyncSession):
    if not is_manager_or_super(user):
        return
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer()
        return

    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase.id,
            Order.status.in_([OrderStatus.paid, OrderStatus.ready_for_pickup]),
        )
    )
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for o in orders.scalars().all():
        u = await session.get(User, o.user_id)
        builder.button(
            text=f"{u.name if u else '?'} вЂ” {format_price(o.total)}",
            callback_data=f"issue:user:{o.id}",
        )
    builder.adjust(1)
    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ Р·Р°РєР°Р· РґР»СЏ РѕС‚РјРµС‚РєРё РІС‹РґР°С‡Рё:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("issue:user:"))
async def mark_issued_actions(callback: CallbackQuery, session: AsyncSession):
    order_id = int(callback.data.split(":")[2])
    order = await session.get(Order, order_id)
    if not order:
        await callback.answer("Р—Р°РєР°Р· РЅРµ РЅР°Р№РґРµРЅ")
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="вњ… РџРѕР»РЅРѕСЃС‚СЊСЋ РІС‹РґР°РЅРѕ", callback_data=f"issue:full:{order_id}")
    builder.button(text="вљ пёЏ Р§Р°СЃС‚РёС‡РЅРѕ", callback_data=f"issue:partial_select:{order_id}")
    builder.button(text="вќЊ РќРµ Р·Р°Р±СЂР°Р»", callback_data=f"issue:not_received:{order_id}")
    builder.adjust(1)

    user = await session.get(User, order.user_id)
    items = await session.execute(
        select(OrderItem).where(OrderItem.order_id == order_id)
    )
    lines = [f"Р—Р°РєР°Р· {user.name if user else '?'}:\n"]
    for item in items.scalars().all():
        lines.append(
            f"- {item.product_name} вЂ” {item.quantity} {item.unit} вЂ” "
            f"{format_price(item.total_price)}"
            f"{' [вљ пёЏ РЅРµ РІС‹РґР°РЅРѕ]' if not item.partial_issued else ''}"
        )
    lines.append(f"\nРС‚РѕРіРѕ: {format_price(order.total)}")

    await callback.message.edit_text(
        "\n".join(lines), reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("issue:full:"))
async def mark_issued_full(callback: CallbackQuery, user: User, session: AsyncSession):
    if not is_manager_or_super(user):
        return
    from datetime import datetime
    order_id = int(callback.data.split(":")[2])
    order = await session.get(Order, order_id)
    if not order:
        await callback.answer()
        return

    order.status = OrderStatus.issued
    order.delivered_at = datetime.utcnow()
    await session.commit()

    from app.services.notification import notify_order_issued
    u = await session.get(User, order.user_id)
    if u:
        await notify_order_issued(callback.bot, u)

    await callback.message.edit_text("вњ… Р—Р°РєР°Р· РѕС‚РјРµС‡РµРЅ РєР°Рє РІС‹РґР°РЅРЅС‹Р№.")
    await callback.answer()


@router.callback_query(F.data.startswith("issue:not_received:"))
async def mark_not_received(callback: CallbackQuery, user: User, session: AsyncSession):
    if not is_manager_or_super(user):
        return
    order_id = int(callback.data.split(":")[2])
    order = await session.get(Order, order_id)
    if not order:
        await callback.answer()
        return
    order.status = OrderStatus.cancelled
    await session.commit()
    await callback.message.edit_text("вњ… Р—Р°РєР°Р· РѕС‚РјРµРЅС‘РЅ (РЅРµСЏРІРєР°).")
    await callback.answer()

