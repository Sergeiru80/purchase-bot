from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, AdminRole
from app.keyboards.admin import get_admin_management_keyboard
from app.keyboards.common import get_cancel_keyboard
from app.services.admin_roles import is_super_admin
from app.services.audit import log_audit, AuditAction

router = Router()


class AdminManageStates(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_role = State()


@router.message(F.text == "рџ‘¤ РЈРїСЂР°РІР»РµРЅРёРµ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР°РјРё")
async def admin_management_menu(message: Message, user: User):
    if not is_super_admin(user):
        await message.answer("РўРѕР»СЊРєРѕ super-Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂ РјРѕР¶РµС‚ СѓРїСЂР°РІР»СЏС‚СЊ Р°РґРјРёРЅР°РјРё.")
        return

    await message.answer(
        "рџ‘¤ РЈРџР РђР’Р›Р•РќРР• РђР”РњРРќРРЎРўР РђРўРћР РђРњР\n\n"
        "Р’С‹Р±РµСЂРёС‚Рµ РґРµР№СЃС‚РІРёРµ:",
        reply_markup=get_admin_management_keyboard(),
    )


@router.callback_query(F.data == "admins:list")
async def admin_list(callback: CallbackQuery, user: User, session: AsyncSession):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    result = await session.execute(
        select(User).where(User.is_admin == True).order_by(User.id)
    )
    admins = result.scalars().all()

    if not admins:
        await callback.message.edit_text("РќРµС‚ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРІ.")
        await callback.answer()
        return

    lines = []
    for a in admins:
        role = a.admin_role.value if a.admin_role else "manager"
        lines.append(f"#{a.id} {a.name or 'вЂ”'} (@{a.username or 'вЂ”'}) вЂ” {role}")

    await callback.message.edit_text(
        "рџ‘¤ РђР”РњРРќРРЎРўР РђРўРћР Р«\n\n" + "\n".join(lines)
    )
    await callback.answer()


@router.callback_query(F.data == "admins:add")
async def admin_add_start(callback: CallbackQuery, state: FSMContext, user: User):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    await state.set_state(AdminManageStates.waiting_for_user_id)
    await callback.message.edit_text(
        "Р’РІРµРґРёС‚Рµ Telegram ID РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ, РєРѕС‚РѕСЂРѕРіРѕ С…РѕС‚РёС‚Рµ РЅР°Р·РЅР°С‡РёС‚СЊ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРј:",
        reply_markup=get_cancel_keyboard(),
    )
    await callback.answer()


@router.message(AdminManageStates.waiting_for_user_id)
async def admin_add_user_id(
    message: Message, state: FSMContext, session: AsyncSession, user: User
):
    if not is_super_admin(user):
        return

    try:
        target_id = int(message.text.strip())
    except ValueError:
        await message.answer("РќРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ ID. Р’РІРµРґРёС‚Рµ С‡РёСЃР»РѕРІРѕР№ Telegram ID:")
        return

    target = await session.get(User, target_id)
    if not target:
        await message.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ СЃ С‚Р°РєРёРј ID РЅРµ РЅР°Р№РґРµРЅ РІ Р±Р°Р·Рµ.")
        await state.clear()
        return

    await state.update_data(target_id=target_id)
    await state.set_state(AdminManageStates.waiting_for_role)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for role in AdminRole:
        builder.button(text=role.value, callback_data=f"role:{role.value}")
    builder.adjust(1)

    await message.answer(
        f"РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ: #{target.id} {target.name or 'вЂ”'}\n"
        f"Р’С‹Р±РµСЂРёС‚Рµ СЂРѕР»СЊ:",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(F.data.startswith("role:"))
async def admin_assign_role(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, user: User
):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    role = AdminRole(callback.data.split(":")[1])
    data = await state.get_data()
    target_id = data.get("target_id")

    target = await session.get(User, target_id)
    if not target:
        await callback.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ.")
        await state.clear()
        return

    old_role = target.admin_role.value if target.admin_role else None
    target.is_admin = True
    target.admin_role = role
    await session.commit()

    await log_audit(
        session, "users", target.id, AuditAction.update,
        performed_by=user.id,
        old_values={"admin_role": old_role},
        new_values={"admin_role": role.value},
    )

    await callback.message.edit_text(
        f"вњ… РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ #{target.id} РЅР°Р·РЅР°С‡РµРЅ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРј СЃ СЂРѕР»СЊСЋ {role.value}."
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "admins:edit")
async def admin_edit_start(callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    result = await session.execute(
        select(User).where(User.is_admin == True).order_by(User.id)
    )
    admins = result.scalars().all()

    if not admins:
        await callback.answer("РќРµС‚ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂРѕРІ.")
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for a in admins:
        builder.button(
            text=f"#{a.id} {a.name or 'вЂ”'} ({a.admin_role.value if a.admin_role else 'вЂ”'})",
            callback_data=f"admins:edit:{a.id}",
        )
    builder.adjust(1)

    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР° РґР»СЏ СЃРјРµРЅС‹ СЂРѕР»Рё:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admins:edit:"))
async def admin_edit_role(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, user: User
):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    target_id = int(callback.data.split(":")[2])
    await state.update_data(target_id=target_id)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for role in AdminRole:
        builder.button(text=role.value, callback_data=f"role:edit:{role.value}")
    builder.adjust(1)

    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ РЅРѕРІСѓСЋ СЂРѕР»СЊ:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("role:edit:"))
async def admin_edit_confirm(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, user: User
):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    role = AdminRole(callback.data.split(":")[2])
    data = await state.get_data()
    target_id = data.get("target_id")

    target = await session.get(User, target_id)
    if not target:
        await callback.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ.")
        await state.clear()
        return

    old_role = target.admin_role.value if target.admin_role else None
    target.admin_role = role
    await session.commit()

    await log_audit(
        session, "users", target.id, AuditAction.update,
        performed_by=user.id,
        old_values={"admin_role": old_role},
        new_values={"admin_role": role.value},
    )

    await callback.message.edit_text(
        f"вњ… Р РѕР»СЊ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ #{target.id} РёР·РјРµРЅРµРЅР° РЅР° {role.value}."
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "admins:remove")
async def admin_remove_start(
    callback: CallbackQuery, user: User, session: AsyncSession
):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    result = await session.execute(
        select(User).where(User.is_admin == True).order_by(User.id)
    )
    admins = result.scalars().all()

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for a in admins:
        if a.id == user.id:
            continue
        builder.button(
            text=f"#{a.id} {a.name or 'вЂ”'} ({a.admin_role.value if a.admin_role else 'вЂ”'})",
            callback_data=f"admins:remove:{a.id}",
        )
    builder.adjust(1)

    await callback.message.edit_text(
        "Р’С‹Р±РµСЂРёС‚Рµ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР° РґР»СЏ СЃРЅСЏС‚РёСЏ:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admins:remove:"))
async def admin_remove_confirm(
    callback: CallbackQuery, session: AsyncSession, user: User
):
    if not is_super_admin(user):
        await callback.answer("РќРµС‚ РїСЂР°РІ.", show_alert=True)
        return

    target_id = int(callback.data.split(":")[2])
    target = await session.get(User, target_id)
    if not target:
        await callback.answer("РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ.")
        return

    if target.id == user.id:
        await callback.answer("РќРµР»СЊР·СЏ СЃРЅСЏС‚СЊ СЃР°РјРѕРіРѕ СЃРµР±СЏ.", show_alert=True)
        return

    target.is_admin = False
    target.admin_role = None
    await session.commit()

    await log_audit(
        session, "users", target.id, AuditAction.update,
        performed_by=user.id,
        old_values={"is_admin": True},
        new_values={"is_admin": False},
    )

    await callback.message.edit_text(
        f"вњ… РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ #{target.id} СЃРЅСЏС‚ СЃ РґРѕР»Р¶РЅРѕСЃС‚Рё Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР°."
    )
    await callback.answer()

