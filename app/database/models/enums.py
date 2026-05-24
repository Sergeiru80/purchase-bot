import enum
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, DECIMAL, Enum, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Index, BigInteger, JSON
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.database.session import Base


class PurchaseStatus(str, enum.Enum):
    inactive = "inactive"
    announced = "announced"
    open = "open"
    closed = "closed"
    finished = "finished"


class DeliveryType(str, enum.Enum):
    courier = "courier"
    pickup = "pickup"
    pickup_point = "pickup_point"


class AdminRole(str, enum.Enum):
    super = "super"
    manager = "manager"
    readonly = "readonly"


class TariffType(str, enum.Enum):
    fixed = "fixed"
    percent = "percent"


class PromoType(str, enum.Enum):
    fixed = "fixed"
    percent = "percent"


class PromoAppliesTo(str, enum.Enum):
    delivery = "delivery"
    all = "all"
    category = "category"
    product = "product"
    cart = "cart"


class PromoUsageType(str, enum.Enum):
    unlimited = "unlimited"
    total_limit = "total_limit"
    once_per_user = "once_per_user"


class SurchargeType(str, enum.Enum):
    percent = "percent"
    fixed = "fixed"


class AppliesTo(str, enum.Enum):
    items = "items"
    delivery = "delivery"
    total = "total"


class ReferralStatus(str, enum.Enum):
    registered = "registered"
    first_order = "first_order"
    bonus_given = "bonus_given"


class BonusType(str, enum.Enum):
    promo = "promo"
    points = "points"
    free_delivery = "free_delivery"


class OrderStatus(str, enum.Enum):
    created = "created"
    confirmed = "confirmed"
    paid = "paid"
    ready_for_pickup = "ready_for_pickup"
    issued = "issued"
    cancelled = "cancelled"


class PaymentAccessType(str, enum.Enum):
    allowed = "allowed"
    excluded = "excluded"


class AuditAction(str, enum.Enum):
    insert = "insert"
    update = "update"
    delete = "delete"


class SubscriptionPlan(str, enum.Enum):
    trial = "trial"
    monthly = "monthly"
    quarterly = "quarterly"
    halfyear = "halfyear"
    yearly = "yearly"


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    expired = "expired"
    cancelled = "cancelled"
    suspended = "suspended"


class PaymentStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    rejected = "rejected"
    refunded = "refunded"


class BlockReason(str, enum.Enum):
    B01 = "B01"
    B02 = "B02"
    B03 = "B03"
    B04 = "B04"
    B05 = "B05"
    B06 = "B06"
    B07 = "B07"
    B08 = "B08"
    B09 = "B09"


BLOCK_REASON_LABELS = {
    BlockReason.B01: "Неявка за заказом",
    BlockReason.B02: "Повторная неявка",
    BlockReason.B03: "Некорректные данные",
    BlockReason.B04: "Спам / флуд",
    BlockReason.B05: "Оскорбления / агрессия",
    BlockReason.B06: "Мошенничество с промокодами",
    BlockReason.B07: "Невозврат товара при отмене",
    BlockReason.B08: "Нарушение правил закупки",
    BlockReason.B09: "По запросу пользователя",
}

BLOCK_REASON_DEFAULT_DAYS = {
    BlockReason.B01: 14,
    BlockReason.B02: 30,
    BlockReason.B03: 7,
    BlockReason.B04: 7,
    BlockReason.B05: 0,
    BlockReason.B06: 0,
    BlockReason.B07: 14,
    BlockReason.B08: 14,
    BlockReason.B09: 0,
}
