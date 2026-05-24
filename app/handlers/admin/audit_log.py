from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, AuditLog
from app.keyboards.admin import get_audit_keyboard

router = Router()


@router.message(F.text == "рџ“‹ РђСѓРґРёС‚ РёР·РјРµРЅРµРЅРёР№")
async def audit_menu(message: Message, user: User, session: AsyncSession):
    if not user.is_admin:
        return

    result = await session.execute(
        select(AuditLog)
        .order_by(desc(AuditLog.id))
        .limit(15)
    )
    logs = result.scalars().all()

    if not logs:
        await message.answer("рџ“‹ Р–СѓСЂРЅР°Р» Р°СѓРґРёС‚Р° РїСѓСЃС‚.")
        return

    lines = []
    for log in logs:
        by = f"Р°РґРјРёРЅ #{log.performed_by}" if log.performed_by else "СЃРёСЃС‚РµРјР°"
        table_map = {"purchases": "Р·Р°РєСѓРїРєР°", "products": "С‚РѕРІР°СЂ", "users": "РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ"}
        tbl = table_map.get(log.table_name, log.table_name)
        lines.append(
            f"#{log.id} [{log.created_at.strftime('%d.%m %H:%M')}] "
            f"{by}: {log.action.value} {tbl}[{log.record_id}]"
        )

    await message.answer(
        "рџ“‹ РџРћРЎР›Р•Р”РќРР• Р”Р•Р™РЎРўР’РРЇ (15)\n\n" + "\n".join(lines),
        reply_markup=get_audit_keyboard(),
    )


@router.callback_query(F.data == "audit:refresh")
async def audit_refresh(callback: CallbackQuery, session: AsyncSession):
    result = await session.execute(
        select(AuditLog)
        .order_by(desc(AuditLog.id))
        .limit(15)
    )
    logs = result.scalars().all()

    lines = []
    for log in logs:
        by = f"Р°РґРјРёРЅ #{log.performed_by}" if log.performed_by else "СЃРёСЃС‚РµРјР°"
        table_map = {"purchases": "Р·Р°РєСѓРїРєР°", "products": "С‚РѕРІР°СЂ", "users": "РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ"}
        tbl = table_map.get(log.table_name, log.table_name)
        lines.append(
            f"#{log.id} [{log.created_at.strftime('%d.%m %H:%M')}] "
            f"{by}: {log.action.value} {tbl}[{log.record_id}]"
        )

    await callback.message.edit_text(
        "рџ“‹ РџРћРЎР›Р•Р”РќРР• Р”Р•Р™РЎРўР’РРЇ (15)\n\n" + "\n".join(lines),
        reply_markup=get_audit_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("audit:log:"))
async def audit_detail(callback: CallbackQuery, session: AsyncSession):
    log_id = int(callback.data.split(":")[2])
    log = await session.get(AuditLog, log_id)
    if not log:
        await callback.answer("Р—Р°РїРёСЃСЊ РЅРµ РЅР°Р№РґРµРЅР°.")
        return

    text = (
        f"рџ“‹ Р”Р•РўРђР›Р Р—РђРџРРЎР #{log.id}\n\n"
        f"РўР°Р±Р»РёС†Р°: {log.table_name}\n"
        f"Р—Р°РїРёСЃСЊ ID: {log.record_id}\n"
        f"Р”РµР№СЃС‚РІРёРµ: {log.action.value}\n"
        f"РљС‚Рѕ: #{log.performed_by or 'СЃРёСЃС‚РµРјР°'}\n"
        f"РљРѕРіРґР°: {log.created_at.strftime('%d.%m.%Y %H:%M:%S')}\n\n"
        f"Р‘С‹Р»Рѕ: {log.old_values or 'вЂ”'}\n"
        f"РЎС‚Р°Р»Рѕ: {log.new_values or 'вЂ”'}"
    )
    await callback.message.edit_text(text)
    await callback.answer()

