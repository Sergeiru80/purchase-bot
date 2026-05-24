from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product, Purchase, PurchaseStatus, Cart, User
from app.keyboards.admin import get_product_management_keyboard
from app.keyboards.common import get_cancel_keyboard, get_yes_no_keyboard
from app.services.purchase import get_current_purchase
from app.services.audit import log_audit, AuditAction
from app.services.admin_roles import is_manager_or_super
from app.states.admin_states import ProductAddStates, ProductEditStates
from app.utils.helpers import parse_decimal

router = Router()


@router.message(F.text == "рџ“¦ РЈРїСЂР°РІР»РµРЅРёРµ С‚РѕРІР°СЂР°РјРё")
async def product_management(message: Message, user: User, session: AsyncSession):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ РґР»СЏ СЂРµРґР°РєС‚РёСЂРѕРІР°РЅРёСЏ.", show_alert=True)
        return

    product_id = int(callback.data.split(":")[2])
    product = await session.get(Product, product_id)
    if not product:
        await callback.answer("РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ")
        return

    cart_count = await session.execute(
        select(Cart).where(Cart.product_id == product_id)
    )
    cart_items = cart_count.scalars().all()
    warning = ""
    if cart_items:
        warning = (
            f"\nвљ  РўРѕРІР°СЂ РІ {len(cart_items)} РєРѕСЂР·РёРЅР°С…. "
            f"РР·РјРµРЅРµРЅРёРµ С†РµРЅС‹ Р·Р°С‚СЂРѕРЅРµС‚ СЃСѓС‰РµСЃС‚РІСѓСЋС‰РёРµ РєРѕСЂР·РёРЅС‹."
        )

    await state.update_data(product_id=product_id)
    await state.set_state(ProductEditStates.waiting_for_field)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="РќР°Р·РІР°РЅРёРµ", callback_data="product:field:name")
    builder.button(text="Р¦РµРЅР°", callback_data="product:field:price")
    builder.button(text="Р•РґРёРЅРёС†Р°", callback_data="product:field:unit")
    builder.button(text="РђРєС‚РёРІРЅРѕСЃС‚СЊ", callback_data="product:field:active")
    builder.adjust(2)

    await callback.message.edit_text(
        f"РўРѕРІР°СЂ: {product.name}\n"
        f"Р¦РµРЅР°: {product.price:.2f} в‚Ѕ/{product.unit}\n"
        f"РђРєС‚РёРІРµРЅ: {'Р”Р°' if product.active else 'РќРµС‚'}\n"
        f"{warning}\n\n"
        f"Р§С‚Рѕ РёР·РјРµРЅРёС‚СЊ?",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(
    ProductEditStates.waiting_for_field, F.data.startswith("product:field:")
)
async def edit_product_field(
    callback: CallbackQuery, state: FSMContext
):
    field = callback.data.split(":")[2]
    await state.update_data(field=field)
    await state.set_state(ProductEditStates.waiting_for_new_value)

    prompts = {
        "name": "Р’РІРµРґРёС‚Рµ РЅРѕРІРѕРµ РЅР°Р·РІР°РЅРёРµ:",
        "price": "Р’РІРµРґРёС‚Рµ РЅРѕРІСѓСЋ С†РµРЅСѓ:",
        "unit": "Р’РІРµРґРёС‚Рµ РЅРѕРІСѓСЋ РµРґРёРЅРёС†Сѓ (РєРі, Рі, С€С‚, Р», СѓРїР°РєРѕРІРєР°):",
        "active": "Р’РєР»СЋС‡РёС‚СЊ?",
    }
    await callback.message.edit_text(prompts.get(field, "Р’РІРµРґРёС‚Рµ РЅРѕРІРѕРµ Р·РЅР°С‡РµРЅРёРµ:"))
    await callback.answer()


@router.message(ProductEditStates.waiting_for_new_value)
async def edit_product_save(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    user: User,
):
    if not user.is_admin or not is_manager_or_super(user):
        return
    data = await state.get_data()
    product = await session.get(Product, data["product_id"])
    if not product:
        await message.answer("вќЊ РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ")
        await state.clear()
        return

    field = data["field"]
    old_values = {}

    try:
        if field == "name":
            old_values["name"] = product.name
            product.name = message.text.strip()
        elif field == "price":
            price = parse_decimal(message.text)
            if price is None or price <= 0:
                await message.answer("РќРµРєРѕСЂСЂРµРєС‚РЅР°СЏ С†РµРЅР°")
                return
            old_values["price"] = str(product.price)
            product.price = price
        elif field == "unit":
            unit = message.text.strip().lower()
            if unit not in ("РєРі", "Рі", "С€С‚", "Р»", "СѓРїР°РєРѕРІРєР°"):
                await message.answer("РќРµРєРѕСЂСЂРµРєС‚РЅР°СЏ РµРґРёРЅРёС†Р°")
                return
            old_values["unit"] = product.unit
            product.unit = unit
        elif field == "active":
            old_values["active"] = product.active
            product.active = message.text.lower() in ("РґР°", "yes", "1", "true")

        await session.commit()

        await log_audit(
            session,
            "products",
            product.id,
            AuditAction.update,
            performed_by=user.id,
            old_values=old_values,
            new_values={field: getattr(product, field)},
        )

        await message.answer(f"вњ… РџРѕР»Рµ В«{field}В» РѕР±РЅРѕРІР»РµРЅРѕ.")
    except Exception as e:
        await message.answer(f"вќЊ РћС€РёР±РєР°: {e}")

    await state.clear()


@router.callback_query(F.data == "product:delete_list")
async def delete_product_list(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin:
        return

    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer()
        return

    result = await session.execute(
        select(Product).where(
            Product.purchase_id == purchase.id,
            Product.is_deleted == False,
        )
    )
    products = result.scalars().all()

    if not products:
        await callback.message.edit_text("РќРµС‚ С‚РѕРІР°СЂРѕРІ РґР»СЏ СѓРґР°Р»РµРЅРёСЏ.")
        await callback.answer()
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    for p in products:
        builder.button(
            text=f"вќЊ {p.name}",
            callback_data=f"product:delete:{p.id}",
        )
    builder.adjust(1)

    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ С‚РѕРІР°СЂ РґР»СЏ СѓРґР°Р»РµРЅРёСЏ:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("product:delete:"))
async def delete_product_confirm(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ РґР»СЏ СѓРґР°Р»РµРЅРёСЏ.", show_alert=True)
        return

    product_id = int(callback.data.split(":")[2])
    product = await session.get(Product, product_id)
    if not product:
        await callback.answer("РўРѕРІР°СЂ РЅРµ РЅР°Р№РґРµРЅ")
        return

    product.is_deleted = True
    product.active = False
    await session.commit()

    await log_audit(
        session,
        "products",
        product.id,
        AuditAction.delete,
        performed_by=user.id,
        old_values={"name": product.name, "active": True},
    )

    await callback.message.edit_text(f"вњ… РўРѕРІР°СЂ В«{product.name}В» СѓРґР°Р»С‘РЅ.")
    await callback.answer()

