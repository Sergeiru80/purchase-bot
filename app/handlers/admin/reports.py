from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from sqlalchemy.ext.asyncio import AsyncSession
from io import BytesIO

from app.database.models import User
from app.keyboards.admin import get_reports_keyboard, get_export_keyboard
from app.services.purchase import get_current_purchase
from app.services.reports import (
    generate_user_report,
    generate_product_report,
    generate_delivery_report,
    generate_promo_report,
    generate_payment_report,
    generate_category_report,
    generate_undelivered_report,
    generate_csv_report,
    generate_excel_report,
    generate_financial_report,
    generate_subscription_report,
)

router = Router()


@router.message(F.text == "рџ“Љ РћС‚С‡С‘С‚С‹")
async def reports_menu(message: Message, user: User):
    if not user.is_admin:
        return

    await message.answer(
        "рџ“Љ Р’С‹Р±РµСЂРёС‚Рµ РѕС‚С‡С‘С‚:",
        reply_markup=get_reports_keyboard(),
    )


async def get_purchase_or_none(session, user):
    purchase = await get_current_purchase(session)
    if not purchase:
        return None
    return purchase


@router.callback_query(F.data.startswith("report:"))
async def generate_report(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin:
        return

    report_type = callback.data.split(":")[1]
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.message.edit_text("РќРµС‚ Р°РєС‚РёРІРЅРѕР№ Р·Р°РєСѓРїРєРё.")
        await callback.answer()
        return

    generators = {
        "users": generate_user_report,
        "products": generate_product_report,
        "delivery": generate_delivery_report,
        "promo": generate_promo_report,
        "payment": generate_payment_report,
        "categories": generate_category_report,
        "undelivered": generate_undelivered_report,
        "financial": generate_financial_report,
    }

    gen = generators.get(report_type)
    if report_type == "subscriptions":
        text = await generate_subscription_report(session)
        await callback.message.edit_text(
            f"рџ“Љ РћС‚С‡С‘С‚ РїРѕ РїРѕРґРїРёСЃРєР°Рј:\n\n{text}"
        )
        await callback.answer()
        return

    if not gen:
        await callback.answer("РќРµРёР·РІРµСЃС‚РЅС‹Р№ С‚РёРї РѕС‚С‡С‘С‚Р°")
        return

    text = await gen(session, purchase.id)

    if len(text) > 4000:
        from app.keyboards.admin import get_export_keyboard

        await callback.message.edit_text(
            "рџ“Љ РћС‚С‡С‘С‚ СЃР»РёС€РєРѕРј РґР»РёРЅРЅС‹Р№. Р’С‹Р±РµСЂРёС‚Рµ С„РѕСЂРјР°С‚ СЌРєСЃРїРѕСЂС‚Р°:",
            reply_markup=get_export_keyboard(),
        )
    else:
        await callback.message.edit_text(
            f"рџ“Љ РћС‚С‡С‘С‚: {purchase.name}\n\n{text}"
        )

    await callback.answer()


@router.callback_query(F.data.startswith("export:"))
async def export_report(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not user.is_admin:
        return

    fmt = callback.data.split(":")[1]
    purchase = await get_current_purchase(session)
    if not purchase:
        await callback.answer("РќРµС‚ Р·Р°РєСѓРїРєРё")
        return

    if fmt == "csv":
        data = await generate_csv_report(session, purchase.id)
        await callback.message.answer_document(
            BufferedInputFile(
                data.getvalue(),
                filename=f"report_{purchase.id}.csv",
            ),
            caption="рџ“Љ РћС‚С‡С‘С‚ CSV",
        )
    elif fmt == "excel":
        data = await generate_excel_report(session, purchase.id)
        await callback.message.answer_document(
            BufferedInputFile(
                data.getvalue(),
                filename=f"report_{purchase.id}.xlsx",
            ),
            caption="рџ“Љ РћС‚С‡С‘С‚ Excel",
        )
    else:
        text = await generate_user_report(session, purchase.id)
        await callback.message.answer(f"рџ“Љ РћС‚С‡С‘С‚:\n\n{text}")

    await callback.answer()

