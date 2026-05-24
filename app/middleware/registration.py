from __future__ import annotations

from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, UserCategory

BLOCKED_BYPASS_TEXT = {"/start", "/policy", "/terms", "/delete_me", "/withdraw", "/cancel", "вќЊ РћС‚РјРµРЅРёС‚СЊ", "РЈР”РђР›РРўР¬"}
BLOCKED_BYPASS_CB = {"docs:policy", "docs:terms", "reg:start"}


class RegistrationMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user_event = None
        if isinstance(event, Message):
            user_event = event
        elif isinstance(event, CallbackQuery):
            user_event = event.message if event.message else None

        if not user_event or not user_event.from_user:
            return await handler(event, data)

        tg_user = user_event.from_user
        session: AsyncSession = data.get("session")

        if session:
            result = await session.execute(
                select(User).where(User.telegram_id == tg_user.id)
            )
            user = result.scalar_one_or_none()

            if not user:
                std_cat = await session.execute(
                    select(UserCategory).where(UserCategory.name == "РЎС‚Р°РЅРґР°СЂС‚")
                )
                default_cat = std_cat.scalar_one_or_none()

                user = User(
                    telegram_id=tg_user.id,
                    name=tg_user.full_name,
                    username=tg_user.username,
                    language_code=tg_user.language_code,
                    category_id=default_cat.id if default_cat else None,
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)

            data["user"] = user
            data["db_user"] = user

            if user.is_blocked and not user.is_admin:
                text = getattr(event, "text", None) or ""
                cb_data = getattr(event, "data", None) or ""
                if isinstance(event, Message) and text in BLOCKED_BYPASS_TEXT:
                    return await handler(event, data)
                if isinstance(event, CallbackQuery) and cb_data in BLOCKED_BYPASS_CB:
                    return await handler(event, data)
                msg = "Р’Р°С€ Р°РєРєР°СѓРЅС‚ Р·Р°Р±Р»РѕРєРёСЂРѕРІР°РЅ."
                if user.block_reason:
                    msg += f"\nРџСЂРёС‡РёРЅР°: {user.block_reason}"
                if isinstance(event, Message):
                    await event.answer(msg)
                elif isinstance(event, CallbackQuery):
                    await event.message.answer(msg)
                    await event.answer()
                return

        return await handler(event, data)

