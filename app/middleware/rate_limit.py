from __future__ import annotations

from typing import Callable, Dict, Any, Awaitable
from datetime import datetime, timedelta

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, CallbackQuery, Message


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self):
        self.user_clicks: Dict[int, datetime] = {}
        self.promo_attempts: Dict[int, list] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user_id = None
        if isinstance(event, (CallbackQuery, Message)):
            user_id = event.from_user.id if event.from_user else None

        if user_id:
            now = datetime.utcnow()
            last_click = self.user_clicks.get(user_id)
            if last_click and (now - last_click).total_seconds() < 0.5:
                return
            self.user_clicks[user_id] = now

        return await handler(event, data)

    def check_promo_attempt(self, user_id: int) -> bool:
        now = datetime.utcnow()
        attempts = self.promo_attempts.get(user_id, [])
        attempts = [t for t in attempts if (now - t).total_seconds() < 60]
        if len(attempts) >= 5:
            return False
        attempts.append(now)
        self.promo_attempts[user_id] = attempts
        return True

