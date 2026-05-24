from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
import json


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    bot_token: str
    admin_telegram_id: int

    db_host: str = "postgres"
    db_port: int = 5432
    db_name: str = "purchase_bot"
    db_user: str = "postgres"
    db_password: str = "postgres"

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0

    bot_webhook_url: Optional[str] = None
    bot_webhook_path: str = "/webhook"
    bot_skip_updates: bool = True

    log_level: str = "INFO"
    log_format: str = "json"

    referral_bonus_type: str = "promo"
    referral_bonus_value: float = 50.0
    referral_min_order_sum: float = 0.0
    referral_max_count: int = 10

    backup_dir: str = "/app/backups"
    backup_retention_days: int = 7

    subscription_enabled: bool = False
    test_mode: bool = False
    test_users_json: str = "[]"

    card_number: str = ""
    pickup_address: str = ""
    pickup_time: str = ""

    min_order_sum: float = 0.0
    min_quantity_per_item: float = 0.0

    @property
    def test_users(self) -> list[int]:
        try:
            return json.loads(self.test_users_json)
        except (json.JSONDecodeError, TypeError):
            return []

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"


settings = Settings()

