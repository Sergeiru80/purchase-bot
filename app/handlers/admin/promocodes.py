from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import PromoCode, PromoAppliesTo, PromoType, PromoUsageType, User
from app.services.purchase import get_current_purchase
from app.services.admin_roles import is_manager_or_super
from app.states.admin_states import PromoCreateStates
from app.utils.helpers import parse_decimal, is_valid_promo_code

router = Router()


@router.message(F.text == "рџЋџ РџСЂРѕРјРѕРєРѕРґС‹")
async def promo_management(message: Message, user: User):
    if not user.is_admin:
        return

    from app.keyboards.admin import get_promo_management_keyboard

    await message.answer(
        "рџЋџ РЈРїСЂР°РІР»РµРЅРёРµ РїСЂРѕРјРѕРєРѕРґР°РјРё:",
        reply_markup=get_promo_management_keyboard(),
    )


@router.callback_query(F.data == "promo:create")
async def create_promo_start(
    callback: CallbackQuery, state: FSMContext, user: User
):
    if not user.is_admin:
        return
    if not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ РґР»СЏ СЃРѕР·РґР°РЅРёСЏ РїСЂРѕРјРѕРєРѕРґРѕРІ.", show_alert=True)
        return

    await state.set_state(PromoCreateStates.waiting_for_code)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ РєРѕРґ РїСЂРѕРјРѕРєРѕРґР° (Р»Р°С‚РёРЅРёС†Р°, С†РёС„СЂС‹, РѕС‚ 2 РґРѕ 50 СЃРёРјРІРѕР»РѕРІ):"
    )
    await callback.answer()


@router.message(PromoCreateStates.waiting_for_code)
async def create_promo_code(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    if not is_valid_promo_code(code):
        await message.answer(
            "РќРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ РєРѕРґ. РСЃРїРѕР»СЊР·СѓР№С‚Рµ Р»Р°С‚РёРЅРёС†Сѓ Рё С†РёС„СЂС‹ (2-50 СЃРёРјРІРѕР»РѕРІ)."
        )
        return

    await state.update_data(code=code)
    await state.set_state(PromoCreateStates.waiting_for_type)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="Р¤РёРєСЃРёСЂРѕРІР°РЅРЅР°СЏ (в‚Ѕ)", callback_data="promo:type:fixed")
    builder.button(text="РџСЂРѕС†РµРЅС‚РЅР°СЏ (%)", callback_data="promo:type:percent")
    builder.adjust(2)

    await message.answer(
        "Р’С‹Р±РµСЂРёС‚Рµ С‚РёРї СЃРєРёРґРєРё:", reply_markup=builder.as_markup()
    )


@router.callback_query(
    PromoCreateStates.waiting_for_type, F.data.startswith("promo:type:")
)
async def create_promo_type(callback: CallbackQuery, state: FSMContext):
    promo_type = callback.data.split(":")[2]
    await state.update_data(type=PromoType.fixed if promo_type == "fixed" else PromoType.percent)
    await state.set_state(PromoCreateStates.waiting_for_value)
    await callback.message.edit_text("Р’РІРµРґРёС‚Рµ Р·РЅР°С‡РµРЅРёРµ СЃРєРёРґРєРё:")
    await callback.answer()


@router.message(PromoCreateStates.waiting_for_value)
async def create_promo_value(message: Message, state: FSMContext):
    value = parse_decimal(message.text)
    if value is None or value <= 0:
        await message.answer("Р’РІРµРґРёС‚Рµ РєРѕСЂСЂРµРєС‚РЅРѕРµ РїРѕР»РѕР¶РёС‚РµР»СЊРЅРѕРµ С‡РёСЃР»Рѕ.")
        return

    await state.update_data(value=value)
    await state.set_state(PromoCreateStates.waiting_for_applies_to)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="РќР° РґРѕСЃС‚Р°РІРєСѓ", callback_data="promo:applies:delivery")
    builder.button(text="РќР° РІСЃРµ С‚РѕРІР°СЂС‹", callback_data="promo:applies:all")
    builder.button(text="РќР° РєР°С‚РµРіРѕСЂРёСЋ", callback_data="promo:applies:category")
    builder.button(text="РќР° С‚РѕРІР°СЂ", callback_data="promo:applies:product")
    builder.button(text="РќР° РєРѕСЂР·РёРЅСѓ", callback_data="promo:applies:cart")
    builder.adjust(2)

    await message.answer(
        "Р’С‹Р±РµСЂРёС‚Рµ, РЅР° С‡С‚Рѕ РґРµР№СЃС‚РІСѓРµС‚ РїСЂРѕРјРѕРєРѕРґ:",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(
    PromoCreateStates.waiting_for_applies_to,
    F.data.startswith("promo:applies:"),
)
async def create_promo_applies(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
):
    applies = callback.data.split(":")[2]
    applies_map = {
        "delivery": PromoAppliesTo.delivery,
        "all": PromoAppliesTo.all,
        "category": PromoAppliesTo.category,
        "product": PromoAppliesTo.product,
        "cart": PromoAppliesTo.cart,
    }
    await state.update_data(applies_to=applies_map[applies])

    if applies == "category":
        from app.database.models import ProductCategory

        cats = await session.execute(select(ProductCategory))
        categories = cats.scalars().all()
        if categories:
            from aiogram.utils.keyboard import InlineKeyboardBuilder

            builder = InlineKeyboardBuilder()
            for cat in categories:
                builder.button(
                    text=cat.name, callback_data=f"promo:cat:{cat.id}"
                )
            builder.adjust(1)
            await state.set_state(PromoCreateStates.waiting_for_category)
            await callback.message.edit_text(
                "Р’С‹Р±РµСЂРёС‚Рµ РєР°С‚РµРіРѕСЂРёСЋ С‚РѕРІР°СЂРѕРІ:",
                reply_markup=builder.as_markup(),
            )
            await callback.answer()
            return
    elif applies == "product":
        purchase = await get_current_purchase(session)
        if purchase:
            from app.database.models import Product

            prods = await session.execute(
                select(Product).where(
                    Product.purchase_id == purchase.id,
                    Product.is_deleted == False,
                )
            )
            products = prods.scalars().all()
            if products:
                from aiogram.utils.keyboard import InlineKeyboardBuilder

                builder = InlineKeyboardBuilder()
                for p in products:
                    builder.button(
                        text=p.name, callback_data=f"promo:prod:{p.id}"
                    )
                builder.adjust(1)
                await state.set_state(PromoCreateStates.waiting_for_product)
                await callback.message.edit_text(
                    "Р’С‹Р±РµСЂРёС‚Рµ С‚РѕРІР°СЂ:", reply_markup=builder.as_markup()
                )
                await callback.answer()
                return

    await state.set_state(PromoCreateStates.waiting_for_min_sum)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ РјРёРЅРёРјР°Р»СЊРЅСѓСЋ СЃСѓРјРјСѓ Р·Р°РєР°Р·Р° (РёР»Рё 0, РµСЃР»Рё РЅРµС‚ РѕРіСЂР°РЅРёС‡РµРЅРёСЏ):"
    )
    await callback.answer()


@router.callback_query(
    PromoCreateStates.waiting_for_category, F.data.startswith("promo:cat:")
)
async def create_promo_category(
    callback: CallbackQuery, state: FSMContext
):
    cat_id = int(callback.data.split(":")[2])
    await state.update_data(category_id=cat_id)
    await state.set_state(PromoCreateStates.waiting_for_min_sum)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ РјРёРЅРёРјР°Р»СЊРЅСѓСЋ СЃСѓРјРјСѓ Р·Р°РєР°Р·Р° (РёР»Рё 0):"
    )
    await callback.answer()


@router.callback_query(
    PromoCreateStates.waiting_for_product, F.data.startswith("promo:prod:")
)
async def create_promo_product(
    callback: CallbackQuery, state: FSMContext
):
    prod_id = int(callback.data.split(":")[2])
    await state.update_data(product_id=prod_id)
    await state.set_state(PromoCreateStates.waiting_for_min_sum)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ РјРёРЅРёРјР°Р»СЊРЅСѓСЋ СЃСѓРјРјСѓ Р·Р°РєР°Р·Р° (РёР»Рё 0):"
    )
    await callback.answer()


@router.message(PromoCreateStates.waiting_for_min_sum)
async def create_promo_min_sum(message: Message, state: FSMContext):
    val = parse_decimal(message.text)
    if val is None:
        await message.answer("Р’РІРµРґРёС‚Рµ С‡РёСЃР»Рѕ.")
        return
    await state.update_data(min_order_sum=val if val > 0 else None)
    await state.set_state(PromoCreateStates.waiting_for_max_discount)
    await message.answer(
        "Р’РІРµРґРёС‚Рµ РјР°РєСЃРёРјР°Р»СЊРЅСѓСЋ СЃРєРёРґРєСѓ (РёР»Рё 0, РµСЃР»Рё Р±РµР· РѕРіСЂР°РЅРёС‡РµРЅРёСЏ):"
    )


@router.message(PromoCreateStates.waiting_for_max_discount)
async def create_promo_max_discount(message: Message, state: FSMContext):
    val = parse_decimal(message.text)
    if val is None:
        await message.answer("Р’РІРµРґРёС‚Рµ С‡РёСЃР»Рѕ.")
        return
    await state.update_data(max_discount=val if val > 0 else None)
    await state.set_state(PromoCreateStates.waiting_for_usage_type)

    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    builder.button(text="Р‘РµР·Р»РёРјРёС‚РЅС‹Р№", callback_data="promo:usage:unlimited")
    builder.button(text="РћР±С‰РёР№ Р»РёРјРёС‚", callback_data="promo:usage:total_limit")
    builder.button(text="РћРґРёРЅ СЂР°Р·", callback_data="promo:usage:once_per_user")
    builder.adjust(1)

    await message.answer(
        "РўРёРї РёСЃРїРѕР»СЊР·РѕРІР°РЅРёСЏ:", reply_markup=builder.as_markup()
    )


@router.callback_query(
    PromoCreateStates.waiting_for_usage_type, F.data.startswith("promo:usage:")
)
async def create_promo_usage_type(
    callback: CallbackQuery, state: FSMContext
):
    usage = callback.data.split(":")[2]
    usage_map = {
        "unlimited": PromoUsageType.unlimited,
        "total_limit": PromoUsageType.total_limit,
        "once_per_user": PromoUsageType.once_per_user,
    }
    usage_type = usage_map[usage]
    await state.update_data(usage_type=usage_type)

    if usage_type in (PromoUsageType.unlimited, PromoUsageType.once_per_user):
        await state.set_state(PromoCreateStates.waiting_for_start_date)
        await callback.message.edit_text(
            "Р’РІРµРґРёС‚Рµ РґР°С‚Сѓ РЅР°С‡Р°Р»Р° (Р”Р”.РњРњ.Р“Р“Р“Р“) РёР»Рё РїСЂРѕРїСѓСЃС‚РёС‚Рµ (0):"
        )
    else:
        await state.set_state(PromoCreateStates.waiting_for_usage_limit)
        await callback.message.edit_text("Р’РІРµРґРёС‚Рµ Р»РёРјРёС‚ РёСЃРїРѕР»СЊР·РѕРІР°РЅРёР№:")
    await callback.answer()


@router.message(PromoCreateStates.waiting_for_usage_limit)
async def create_promo_usage_limit(message: Message, state: FSMContext):
    try:
        limit = int(message.text.strip())
        if limit <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Р’РІРµРґРёС‚Рµ С†РµР»РѕРµ РїРѕР»РѕР¶РёС‚РµР»СЊРЅРѕРµ С‡РёСЃР»Рѕ.")
        return
    await state.update_data(usage_limit=limit)
    await state.set_state(PromoCreateStates.waiting_for_start_date)
    await message.answer(
        "Р’РІРµРґРёС‚Рµ РґР°С‚Сѓ РЅР°С‡Р°Р»Р° (Р”Р”.РњРњ.Р“Р“Р“Р“) РёР»Рё 0 РґР»СЏ РїСЂРѕРїСѓСЃРєР°:"
    )


@router.message(PromoCreateStates.waiting_for_start_date)
async def create_promo_start_date(message: Message, state: FSMContext):
    text = message.text.strip()
    start_date = None
    if text != "0":
        try:
            start_date = datetime.strptime(text, "%d.%m.%Y")
        except ValueError:
            await message.answer(
                "РќРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ С„РѕСЂРјР°С‚. РСЃРїРѕР»СЊР·СѓР№С‚Рµ Р”Р”.РњРњ.Р“Р“Р“Р“ РёР»Рё 0."
            )
            return
    await state.update_data(start_date=start_date)
    await state.set_state(PromoCreateStates.waiting_for_end_date)
    await message.answer(
        "Р’РІРµРґРёС‚Рµ РґР°С‚Сѓ РѕРєРѕРЅС‡Р°РЅРёСЏ (Р”Р”.РњРњ.Р“Р“Р“Р“) РёР»Рё 0 РґР»СЏ РїСЂРѕРїСѓСЃРєР°:"
    )


@router.message(PromoCreateStates.waiting_for_end_date)
async def create_promo_end_date(
    message: Message, state: FSMContext, session: AsyncSession
):
    text = message.text.strip()
    end_date = None
    if text != "0":
        try:
            end_date = datetime.strptime(text, "%d.%m.%Y")
        except ValueError:
            await message.answer(
                "РќРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ С„РѕСЂРјР°С‚. РСЃРїРѕР»СЊР·СѓР№С‚Рµ Р”Р”.РњРњ.Р“Р“Р“Р“ РёР»Рё 0."
            )
            return

    data = await state.get_data()
    purchase = await get_current_purchase(session)

    promo = PromoCode(
        code=data["code"],
        type=data["type"],
        value=data["value"],
        applies_to=data["applies_to"],
        category_id=data.get("category_id"),
        product_id=data.get("product_id"),
        min_order_sum=data.get("min_order_sum"),
        max_discount=data.get("max_discount"),
        usage_type=data["usage_type"],
        usage_limit=data.get("usage_limit"),
        start_date=data.get("start_date"),
        end_date=end_date,
        purchase_id=purchase.id if purchase else None,
        active=True,
    )
    session.add(promo)
    await session.commit()

    await message.answer(
        f"вњ… РџСЂРѕРјРѕРєРѕРґ {promo.code} СЃРѕР·РґР°РЅ!\n"
        f"РўРёРї: {promo.type.value}\n"
        f"Р—РЅР°С‡РµРЅРёРµ: {promo.value}\n"
        f"Р”РµР№СЃС‚РІСѓРµС‚ РЅР°: {promo.applies_to.value}"
    )
    await state.clear()

