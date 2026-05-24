from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class SubscriptionPayStates(StatesGroup):
    waiting_for_proof = State()

from app.database.models import User, Subscription, SubscriptionPlan, SubscriptionStatus, SubscriptionPayment, PaymentStatus
from app.services.subscription import (
    SUBSCRIPTION_PRICES,
    SUBSCRIPTION_LABELS,
    SUBSCRIPTION_DURATION_DAYS,
    create_pending_payment,
    has_active_subscription,
)
from app.config import settings
from app.services.admin_roles import is_manager_or_super
from app.utils.helpers import format_price

router = Router()


def subscription_plan_from_str(s: str) -> SubscriptionPlan:
    mapping = {
        "monthly": SubscriptionPlan.monthly,
        "quarterly": SubscriptionPlan.quarterly,
        "halfyear": SubscriptionPlan.halfyear,
        "yearly": SubscriptionPlan.yearly,
    }
    return mapping.get(s, SubscriptionPlan.monthly)


@router.message(F.text == "рџ’і РњРѕСЏ РїРѕРґРїРёСЃРєР°")
async def show_subscription(message: Message, user: User, session: AsyncSession):
    if not settings.subscription_enabled:
        await message.answer("РЎРёСЃС‚РµРјР° РїРѕРґРїРёСЃРѕРє РѕС‚РєР»СЋС‡РµРЅР° Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРј.")
        return

    sub_result = await session.execute(
        select(Subscription).where(
            Subscription.user_id == user.id,
            Subscription.status.in_([SubscriptionStatus.active, SubscriptionStatus.suspended]),
        ).order_by(Subscription.end_date.desc()).limit(1)
    )
    sub = sub_result.scalar_one_or_none()

    if sub and sub.end_date and sub.end_date > __import__("datetime").datetime.utcnow():
        text = (
            f"рџ’і РњРѕСЏ РїРѕРґРїРёСЃРєР°\n\n"
            f"РўР°СЂРёС„: {SUBSCRIPTION_LABELS.get(sub.plan_type, sub.plan_type.value)}\n"
            f"РЎС‚Р°С‚СѓСЃ: {'Р°РєС‚РёРІРЅР°' if sub.status == SubscriptionStatus.active else 'Р·Р°РјРѕСЂРѕР¶РµРЅР°'}\n"
            f"Р”РµР№СЃС‚РІСѓРµС‚ РґРѕ: {sub.end_date.strftime('%d.%m.%Y')}\n"
            f"Р¦РµРЅР°: {format_price(sub.price)}"
        )

        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(text="рџ“њ РСЃС‚РѕСЂРёСЏ РїР»Р°С‚РµР¶РµР№", callback_data="sub:history")
        builder.adjust(1)
    else:
        text = "рџ’і РЈ РІР°СЃ РЅРµС‚ Р°РєС‚РёРІРЅРѕР№ РїРѕРґРїРёСЃРєРё. Р”Р»СЏ РѕС„РѕСЂРјР»РµРЅРёСЏ Р·Р°РєР°Р·РѕРІ РІС‹Р±РµСЂРёС‚Рµ С‚Р°СЂРёС„:"

        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        for plan in [SubscriptionPlan.monthly, SubscriptionPlan.quarterly,
                     SubscriptionPlan.halfyear, SubscriptionPlan.yearly]:
            price = SUBSCRIPTION_PRICES[plan]
            label = SUBSCRIPTION_LABELS[plan]
            days = SUBSCRIPTION_DURATION_DAYS[plan]
            builder.button(
                text=f"{label} вЂ” {format_price(price)} ({days} РґРЅ.)",
                callback_data=f"sub:select:{plan.value}",
            )
        builder.adjust(1)

    await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("sub:select:"))
async def select_subscription_plan(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    plan_str = callback.data.split(":")[2]
    plan = subscription_plan_from_str(plan_str)
    price = SUBSCRIPTION_PRICES[plan]
    label = SUBSCRIPTION_LABELS[plan]
    days = SUBSCRIPTION_DURATION_DAYS[plan]

    text = (
        f"рџ’і РћРїР»Р°С‚Р° РїРѕРґРїРёСЃРєРё В«{label} вЂ” {format_price(price)}В»\n\n"
        f"РџРµСЂРµРІРµРґРёС‚Рµ {format_price(price)} РЅР° РєР°СЂС‚Сѓ:\n"
        f"{settings.card_number}\n\n"
        f"РџРѕСЃР»Рµ РїРµСЂРµРІРѕРґР° РЅР°Р¶РјРёС‚Рµ В«вњ… РЇ РѕРїР»Р°С‚РёР»В» Рё РїСЂРёРєСЂРµРїРёС‚Рµ СЃРєСЂРёРЅС€РѕС‚."
    )

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="вњ… РЇ РѕРїР»Р°С‚РёР»", callback_data=f"sub:pay:{plan.value}")
    builder.button(text="рџ”™ РќР°Р·Р°Рґ", callback_data="sub:back")
    builder.adjust(1)

    await callback.message.edit_text(text, reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data.startswith("sub:pay:"))
async def pay_subscription(
    callback: CallbackQuery, state, user: User
):
    plan_str = callback.data.split(":")[2]
    await state.update_data(sub_plan=plan_str)
    await state.set_state(SubscriptionPayStates.waiting_for_proof)
    await callback.message.edit_text(
        "РћС‚РїСЂР°РІСЊС‚Рµ СЃРєСЂРёРЅС€РѕС‚ РёР»Рё С‡РµРє РѕР± РѕРїР»Р°С‚Рµ (С„РѕС‚Рѕ РёР»Рё С‚РµРєСЃС‚РѕРІРѕРµ РїРѕРґС‚РІРµСЂР¶РґРµРЅРёРµ).\n"
        "РР»Рё РЅР°Р¶РјРёС‚Рµ В«РџСЂРѕРїСѓСЃС‚РёС‚СЊВ», С‡С‚РѕР±С‹ РїСЂРѕСЃС‚Рѕ РїРѕРґС‚РІРµСЂРґРёС‚СЊ РїРµСЂРµРІРѕРґ."
    )
    await callback.answer()


@router.message(SubscriptionPayStates.waiting_for_proof, F.photo | (F.text == "РџСЂРѕРїСѓСЃС‚РёС‚СЊ"))
async def process_payment_proof(message: Message, user: User, session: AsyncSession, state: FSMContext):

    data = await state.get_data()
    plan_str = data.get("sub_plan", "monthly")
    plan = subscription_plan_from_str(plan_str)

    proof_file_id = message.photo[-1].file_id if message.photo else None

    sub, payment = await create_pending_payment(
        session, user.id, plan, proof_file_id
    )

    admins = await session.execute(
        select(User).where(User.is_admin == True)
    )
    bot = message.bot
    for admin in admins.scalars().all():
        try:
            admin_text = (
                f"рџ’і РќРѕРІС‹Р№ РїР»Р°С‚С‘Р¶ РѕС‚ @{user.username or user.name}\n"
                f"РџРѕРґРїРёСЃРєР°: {SUBSCRIPTION_LABELS[plan]}\n"
                f"РЎСѓРјРјР°: {format_price(payment.amount)}\n"
                f"РЎС‚Р°С‚СѓСЃ: РѕР¶РёРґР°РµС‚ РїРѕРґС‚РІРµСЂР¶РґРµРЅРёСЏ"
            )
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(
                text="вњ… РџРѕРґС‚РІРµСЂРґРёС‚СЊ",
                callback_data=f"admin:confirm_pay:{payment.id}",
            )
            builder.button(
                text="вќЊ РћС‚РєР»РѕРЅРёС‚СЊ",
                callback_data=f"admin:reject_pay:{payment.id}",
            )
            if proof_file_id:
                await bot.send_photo(
                    admin.telegram_id,
                    proof_file_id,
                    caption=admin_text,
                    reply_markup=builder.as_markup(),
                )
            else:
                await bot.send_message(
                    admin.telegram_id, admin_text, reply_markup=builder.as_markup()
                )
        except Exception:
            pass

    await message.answer(
        f"вњ… Р—Р°СЏРІРєР° РЅР° РѕРїР»Р°С‚Сѓ РѕС‚РїСЂР°РІР»РµРЅР° Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂСѓ.\n"
        f"РљР°Рє С‚РѕР»СЊРєРѕ РїР»Р°С‚С‘Р¶ РїРѕРґС‚РІРµСЂРґСЏС‚, РІС‹ РїРѕР»СѓС‡РёС‚Рµ СѓРІРµРґРѕРјР»РµРЅРёРµ."
    )
    await state.clear()


@router.callback_query(F.data == "sub:history")
async def show_payment_history(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    payments = await session.execute(
        select(SubscriptionPayment).where(
            SubscriptionPayment.user_id == user.id
        ).order_by(SubscriptionPayment.created_at.desc()).limit(10)
    )
    lines = ["рџ“њ РСЃС‚РѕСЂРёСЏ РїР»Р°С‚РµР¶РµР№:\n"]
    for p in payments.scalars().all():
        status_label = {
            PaymentStatus.pending: "РѕР¶РёРґР°РµС‚",
            PaymentStatus.confirmed: "РїРѕРґС‚РІРµСЂР¶РґС‘РЅ",
            PaymentStatus.rejected: "РѕС‚РєР»РѕРЅС‘РЅ",
            PaymentStatus.refunded: "РІРѕР·РІСЂР°С‰С‘РЅ",
        }.get(p.status, p.status.value)
        lines.append(
            f"- {format_price(p.amount)} вЂ” {status_label} "
            f"({p.created_at.strftime('%d.%m.%Y')})"
        )

    await callback.message.edit_text("\n".join(lines) or "РќРµС‚ РїР»Р°С‚РµР¶РµР№.")
    await callback.answer()


@router.callback_query(F.data.startswith("admin:confirm_pay:"))
async def admin_confirm_payment(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin or not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°")
        return

    payment_id = int(callback.data.split(":")[2])
    from app.services.subscription import confirm_payment
    try:
        await confirm_payment(session, payment_id, user.id)
        await callback.message.edit_text("вњ… РџР»Р°С‚С‘Р¶ РїРѕРґС‚РІРµСЂР¶РґС‘РЅ.")
    except ValueError as e:
        await callback.message.edit_text(f"вќЊ {e}")
    await callback.answer()


@router.callback_query(F.data.startswith("admin:reject_pay:"))
async def admin_reject_payment(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin or not is_manager_or_super(user):
        await callback.answer("РќРµС‚ РґРѕСЃС‚СѓРїР°")
        return

    payment_id = int(callback.data.split(":")[2])
    from app.services.subscription import reject_payment
    try:
        await reject_payment(session, payment_id, user.id, "РћС‚РєР»РѕРЅРµРЅРѕ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРј")
        await callback.message.edit_text("вњ… РџР»Р°С‚С‘Р¶ РѕС‚РєР»РѕРЅС‘РЅ.")
    except ValueError as e:
        await callback.message.edit_text(f"вќЊ {e}")
    await callback.answer()

