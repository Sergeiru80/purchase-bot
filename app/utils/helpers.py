from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
import re


def format_price(amount: Decimal) -> str:
    return f"{amount:.2f} в‚Ѕ".replace(".", ",")


def max_zero(value: Decimal) -> Decimal:
    return max(Decimal("0"), value)


def generate_referral_code(telegram_id: int) -> str:
    return f"ref{telegram_id}"


def parse_decimal(value: str) -> Optional[Decimal]:
    try:
        value = value.replace(",", ".").strip()
        return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (ValueError, ArithmeticError):
        return None


def truncate_text(text: str, max_length: int = 100) -> str:
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def is_valid_promo_code(code: str) -> bool:
    return bool(re.match(r"^[A-Za-z0-9_]{2,50}$", code))

