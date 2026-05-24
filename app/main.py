from __future__ import annotations

import asyncio
import logging
import sys
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from sqlalchemy import select

from app.config import settings
from app.database.session import init_db, async_session, close_db
from app.database.models import User, UserCategory, TariffType, Purchase, PurchaseStatus, AdminRole
from app.middleware.registration import RegistrationMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.db_session import DBSessionMiddleware
from app.handlers.common import router as common_router
from app.handlers.admin.purchase import router as admin_purchase_router
from app.handlers.admin.products import router as admin_products_router
from app.handlers.admin.users import router as admin_users_router
from app.handlers.admin.delivery import router as admin_delivery_router
from app.handlers.admin.promocodes import router as admin_promocodes_router
from app.handlers.admin.payments import router as admin_payments_router
from app.handlers.admin.referrals import router as admin_referrals_router
from app.handlers.admin.reports import router as admin_reports_router
from app.handlers.admin.block_users import router as admin_block_router
from app.handlers.admin.issuance import router as admin_issuance_router
from app.handlers.admin.mailing import router as admin_mailing_router
from app.handlers.admin.bot_settings import router as admin_bot_settings_router
from app.handlers.admin.audit_log import router as admin_audit_router
from app.handlers.admin.admin_management import router as admin_admins_router
from app.handlers.user.registration import router as user_registration_router
from app.handlers.user.products import router as user_products_router
from app.handlers.user.cart import router as user_cart_router
from app.handlers.user.profile import router as user_profile_router
from app.handlers.user.referrals import router as user_referrals_router
from app.handlers.user.subscription_h import router as user_subscription_router


def setup_logging():
    log_format = settings.log_format
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    if log_format == "json":
        formatter = logging.Formatter(
            '{"time": "%(asctime)s", "level": "%(levelname)s", '
            '"module": "%(module)s", "message": "%(message)s"}'
        )
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(handler)

    return root_logger


async def ensure_default_categories():
    async with async_session() as session:
        result = await session.execute(
            select(UserCategory).where(UserCategory.name == "РЎС‚Р°РЅРґР°СЂС‚")
        )
        if not result.scalar_one_or_none():
            default_categories = [
                UserCategory(
                    name="РЎС‚Р°РЅРґР°СЂС‚",
                    delivery_tariff_type=TariffType.fixed,
                    delivery_value=150,
                ),
                UserCategory(
                    name="РџРµРЅСЃРёРѕРЅРµСЂ",
                    delivery_tariff_type=TariffType.fixed,
                    delivery_value=50,
                ),
                UserCategory(
                    name="РњРЅРѕРіРѕРґРµС‚РЅР°СЏ СЃРµРјСЊСЏ",
                    delivery_tariff_type=TariffType.fixed,
                    delivery_value=0,
                ),
                UserCategory(
                    name="РРЅРІР°Р»РёРґРЅРѕСЃС‚СЊ",
                    delivery_tariff_type=TariffType.fixed,
                    delivery_value=0,
                ),
                UserCategory(
                    name="VIP",
                    delivery_tariff_type=TariffType.fixed,
                    delivery_value=0,
                ),
            ]
            for cat in default_categories:
                session.add(cat)
            await session.commit()


async def ensure_primary_admin():
    async with async_session() as session:
        result = await session.execute(
            select(User).where(
                User.telegram_id == settings.admin_telegram_id
            )
        )
        admin = result.scalar_one_or_none()
        if admin:
            admin.is_admin = True
            admin.admin_role = AdminRole.super
        else:
            admin = User(
                telegram_id=settings.admin_telegram_id,
                name="Primary Admin",
                is_admin=True,
                admin_role=AdminRole.super,
            )
            session.add(admin)
        await session.commit()


async def main():
    logger = setup_logging()
    logger.info("Starting bot...")

    await init_db()
    await ensure_default_categories()
    await ensure_primary_admin()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = MemoryStorage()

    dp = Dispatcher(storage=storage)
    dp.update.middleware(DBSessionMiddleware())
    dp.message.middleware(RegistrationMiddleware())
    dp.callback_query.middleware(RegistrationMiddleware())
    dp.message.middleware(RateLimitMiddleware())
    dp.callback_query.middleware(RateLimitMiddleware())

    dp.include_router(common_router)
    dp.include_router(user_registration_router)
    dp.include_router(user_subscription_router)
    dp.include_router(admin_purchase_router)
    dp.include_router(admin_products_router)
    dp.include_router(admin_users_router)
    dp.include_router(admin_delivery_router)
    dp.include_router(admin_promocodes_router)
    dp.include_router(admin_payments_router)
    dp.include_router(admin_referrals_router)
    dp.include_router(admin_reports_router)
    dp.include_router(admin_block_router)
    dp.include_router(admin_issuance_router)
    dp.include_router(admin_mailing_router)
    dp.include_router(admin_bot_settings_router)
    dp.include_router(admin_audit_router)
    dp.include_router(admin_admins_router)
    dp.include_router(user_products_router)
    dp.include_router(user_cart_router)
    dp.include_router(user_profile_router)
    dp.include_router(user_referrals_router)

    if settings.bot_webhook_url:
        await bot.set_webhook(
            url=f"{settings.bot_webhook_url}{settings.bot_webhook_path}",
            drop_pending_updates=settings.bot_skip_updates,
        )
        logger.info(f"Webhook set to {settings.bot_webhook_url}")
    else:
        if settings.bot_skip_updates:
            await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Starting polling...")
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
        )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped")
    finally:
        asyncio.run(close_db())

