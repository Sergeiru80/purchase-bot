from __future__ import annotations

from decimal import Decimal
from typing import List
from io import BytesIO

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Order,
    OrderItem,
    OrderStatus,
    User,
    UserCategory,
    Purchase,
    PurchaseStatus,
    PromoCode,
    PromoUsage,
    PaymentMethod,
    Product,
    Subscription,
    SubscriptionPayment,
    SubscriptionPlan,
    SubscriptionStatus,
    PaymentStatus,
)
from app.utils.helpers import format_price


async def generate_user_report(
    session: AsyncSession, purchase_id: int
) -> str:
    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
    )
    lines = []
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        category = None
        if user and user.category_id:
            category = await session.get(UserCategory, user.category_id)

        items = await session.execute(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        item_lines = []
        for item in items.scalars().all():
            item_lines.append(
                f"- {item.product_name} вЂ” {item.quantity} {item.unit} вЂ” {format_price(item.total_price)}"
            )

        cat_name = category.name if category else "РќРµ СѓРєР°Р·Р°РЅР°"
        lines.append(f"{user.name} ({cat_name}):")
        lines.extend(item_lines)
        lines.append(f"РўРѕРІР°СЂС‹: {format_price(order.items_sum)}")
        lines.append(f"Р”РѕСЃС‚Р°РІРєР°: {format_price(order.delivery_price)}")
        if order.delivery_discount > 0:
            lines.append(
                f"РџСЂРѕРјРѕРєРѕРґ РЅР° РґРѕСЃС‚Р°РІРєСѓ: в€’{format_price(order.delivery_discount)}"
            )
        if order.items_discount > 0:
            lines.append(
                f"РџСЂРѕРјРѕРєРѕРґ РЅР° С‚РѕРІР°СЂС‹: в€’{format_price(order.items_discount)}"
            )
        if order.payment_extra > 0:
            lines.append(
                f"РќР°РґР±Р°РІРєР° Р·Р° РѕРїР»Р°С‚Сѓ: +{format_price(order.payment_extra)}"
            )
        lines.append(f"РС‚РѕРіРѕ: {format_price(order.total)}")
        lines.append("")

    return "\n".join(lines) if lines else "РќРµС‚ Р·Р°РєР°Р·РѕРІ"


async def generate_product_report(
    session: AsyncSession, purchase_id: int
) -> str:
    items = await session.execute(
        select(
            OrderItem.product_name,
            OrderItem.unit,
            func.sum(OrderItem.quantity),
            func.count(func.distinct(Order.id)),
            func.count(func.distinct(Order.user_id)),
        )
        .select_from(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
        .group_by(OrderItem.product_name, OrderItem.unit)
    )

    lines = []
    for row in items.all():
        name, unit, total_qty, order_count, user_count = row
        lines.append(
            f"- {name} вЂ” {total_qty:.2f} {unit} (Р·Р°РєР°Р·Р°РЅРѕ {order_count} СЂР°Р·, {user_count} РїРѕР»СЊР·РѕРІР°С‚РµР»РµР№)"
        )

    return "\n".join(lines) if lines else "РќРµС‚ С‚РѕРІР°СЂРѕРІ"


async def generate_delivery_report(
    session: AsyncSession, purchase_id: int
) -> str:
    result = await session.execute(
        select(
            UserCategory.name,
            func.count(func.distinct(Order.id)),
            func.sum(Order.delivery_price),
        )
        .select_from(Order)
        .join(User, Order.user_id == User.id)
        .join(UserCategory, User.category_id == UserCategory.id)
        .where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
        .group_by(UserCategory.name)
    )

    lines = []
    total_delivery = Decimal("0")
    for row in result.all():
        cat_name, order_count, delivery_sum = row
        delivery_sum = delivery_sum or Decimal("0")
        lines.append(
            f"- {cat_name} вЂ” {order_count} Р·Р°РєР°Р·РѕРІ вЂ” {format_price(delivery_sum)}"
        )
        total_delivery += delivery_sum

    lines.append(f"\nР’СЃРµРіРѕ СЃРѕР±СЂР°РЅРѕ Р·Р° РґРѕСЃС‚Р°РІРєСѓ: {format_price(total_delivery)}")
    return "\n".join(lines)


async def generate_undelivered_report(
    session: AsyncSession, purchase_id: int
) -> str:
    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase_id,
            Order.status.in_(
                [OrderStatus.created, OrderStatus.confirmed, OrderStatus.paid]
            ),
        )
    )

    lines = []
    total_sum = Decimal("0")
    count = 0
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        lines.append(
            f"- {user.name} вЂ” {format_price(order.total)} вЂ” РЅРµ РІС‹РґР°РЅ"
        )
        total_sum += order.total
        count += 1

    lines.append(f"\nРС‚РѕРіРѕ РЅРµРІС‹РґР°РЅРѕ: {count} Р·Р°РєР°Р·РѕРІ, {format_price(total_sum)}")
    return "\n".join(lines)


async def generate_promo_report(
    session: AsyncSession, purchase_id: int
) -> str:
    promos = await session.execute(
        select(PromoCode).where(PromoCode.purchase_id == purchase_id)
    )

    lines = []
    for promo in promos.scalars().all():
        total_discount = await session.execute(
            select(func.sum(PromoUsage.discount_amount)).where(
                PromoUsage.promo_id == promo.id
            )
        )
        discount_sum = total_discount.scalar() or Decimal("0")
        status = "Р°РєС‚РёРІРµРЅ" if promo.active else "РёСЃС‚С‘Рє"
        lines.append(
            f"- {promo.code} вЂ” {promo.used_count} РёСЃРї. вЂ” {format_price(discount_sum)} вЂ” {status}"
        )

    return "\n".join(lines) if lines else "РќРµС‚ РїСЂРѕРјРѕРєРѕРґРѕРІ"


async def generate_payment_report(
    session: AsyncSession, purchase_id: int
) -> str:
    result = await session.execute(
        select(
            PaymentMethod.name,
            func.count(func.distinct(Order.id)),
            func.sum(Order.payment_extra),
        )
        .select_from(Order)
        .join(PaymentMethod, Order.payment_method_id == PaymentMethod.id)
        .where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
        .group_by(PaymentMethod.name)
    )

    lines = []
    for row in result.all():
        name, count, extra_sum = row
        extra_sum = extra_sum or Decimal("0")
        lines.append(
            f"- {name} вЂ” {count} Р·Р°РєР°Р·РѕРІ вЂ” {format_price(extra_sum)}"
        )

    return "\n".join(lines) if lines else "РќРµС‚ РґР°РЅРЅС‹С…"


async def generate_category_report(
    session: AsyncSession, purchase_id: int
) -> str:
    result = await session.execute(
        select(
            UserCategory.name,
            func.count(func.distinct(User.id)),
            func.count(func.distinct(Order.id)),
            func.avg(Order.total),
            func.sum(Order.delivery_price),
        )
        .select_from(Order)
        .join(User, Order.user_id == User.id)
        .join(UserCategory, User.category_id == UserCategory.id)
        .where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
        .group_by(UserCategory.name)
    )

    lines = [
        f"{'РљР°С‚РµРіРѕСЂРёСЏ':<20} {'РџРѕР»СЊР·.':<8} {'Р—Р°РєР°Р·С‹':<8} {'РЎСЂ. С‡РµРє':<12} {'Р”РѕСЃС‚Р°РІРєР°':<12}"
    ]
    lines.append("-" * 60)
    for row in result.all():
        cat_name, users, orders, avg_total, delivery = row
        avg = avg_total or Decimal("0")
        delivery = delivery or Decimal("0")
        lines.append(
            f"{cat_name:<20} {users:<8} {orders:<8} {format_price(avg):<12} {format_price(delivery):<12}"
        )

    return "\n".join(lines)


async def generate_csv_report(
    session: AsyncSession, purchase_id: int
) -> BytesIO:
    import csv

    output = BytesIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ",
            "РљР°С‚РµРіРѕСЂРёСЏ",
            "РўРѕРІР°СЂС‹",
            "Р”РѕСЃС‚Р°РІРєР°",
            "РЎРєРёРґРєР° С‚РѕРІР°СЂС‹",
            "РЎРєРёРґРєР° РґРѕСЃС‚Р°РІРєР°",
            "РќР°РґР±Р°РІРєР°",
            "РС‚РѕРіРѕ",
            "РЎС‚Р°С‚СѓСЃ",
        ]
    )

    orders = await session.execute(
        select(Order).where(Order.purchase_id == purchase_id)
    )
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        user_name = user.name if user else "РќРµРёР·РІРµСЃС‚РЅРѕ"

        category = None
        if user and user.category_id:
            category = await session.get(UserCategory, user.category_id)

        writer.writerow(
            [
                user_name,
                category.name if category else "",
                float(order.items_sum),
                float(order.delivery_price),
                float(order.items_discount),
                float(order.delivery_discount),
                float(order.payment_extra),
                float(order.total),
                order.status.value,
            ]
        )

    output.seek(0)
    return output


async def generate_excel_report(
    session: AsyncSession, purchase_id: int
) -> BytesIO:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Р—Р°РєР°Р·С‹"
    ws.append(
        [
            "РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ",
            "РљР°С‚РµРіРѕСЂРёСЏ",
            "РўРѕРІР°СЂС‹",
            "Р”РѕСЃС‚Р°РІРєР°",
            "РЎРєРёРґРєР° С‚РѕРІР°СЂС‹",
            "РЎРєРёРґРєР° РґРѕСЃС‚Р°РІРєР°",
            "РќР°РґР±Р°РІРєР°",
            "РС‚РѕРіРѕ",
            "РЎС‚Р°С‚СѓСЃ",
        ]
    )

    orders = await session.execute(
        select(Order).where(Order.purchase_id == purchase_id)
    )
    for order in orders.scalars().all():
        user = await session.get(User, order.user_id)
        user_name = user.name if user else "РќРµРёР·РІРµСЃС‚РЅРѕ"

        category = None
        if user and user.category_id:
            category = await session.get(UserCategory, user.category_id)

        ws.append(
            [
                user_name,
                category.name if category else "",
                float(order.items_sum),
                float(order.delivery_price),
                float(order.items_discount),
                float(order.delivery_discount),
                float(order.payment_extra),
                float(order.total),
                order.status.value,
            ]
        )

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output


async def generate_financial_report(
    session: AsyncSession, purchase_id: int
) -> str:
    orders = await session.execute(
        select(Order).where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
    )
    orders_list = list(orders.scalars().all())

    purchase = await session.get(Purchase, purchase_id)

    items_result = await session.execute(
        select(
            OrderItem.product_name,
            OrderItem.unit,
            func.sum(OrderItem.quantity),
            func.sum(OrderItem.total_price),
        )
        .select_from(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .where(
            Order.purchase_id == purchase_id,
            Order.status != OrderStatus.cancelled,
        )
        .group_by(OrderItem.product_name, OrderItem.unit)
    )

    lines = [
        f"рџ“Љ Р¤РёРЅР°РЅСЃРѕРІС‹Р№ РѕС‚С‡С‘С‚ РїРѕ Р·Р°РєСѓРїРєРµ В«{purchase.name if purchase else 'N/A'}В»\n"
    ]
    lines.append("РџСЂРѕРґР°Р¶Рё:")

    products = await session.execute(
        select(Product).where(
            Product.purchase_id == purchase_id,
            Product.is_deleted == False,
        )
    )
    product_map = {}
    for p in products.scalars().all():
        product_map[p.name] = p

    total_revenue = Decimal("0")
    total_cost = Decimal("0")
    item_profits = []

    for row in items_result.all():
        name, unit, total_qty, total_rev = row
        total_rev = total_rev or Decimal("0")
        total_revenue += total_rev
        prod = product_map.get(name)
        cost_price = prod.purchase_price if prod and prod.purchase_price else None
        qty = total_qty or Decimal("0")
        if cost_price:
            cost = cost_price * qty
            profit = total_rev - cost
            total_cost += cost
            item_profits.append(
                f"- {name} вЂ” РїСЂРѕРґР°РЅРѕ {qty:.2f} {unit} вЂ” "
                f"РІС‹СЂСѓС‡РєР° {format_price(total_rev)} вЂ” "
                f"СЃРµР±РµСЃС‚РѕРёРјРѕСЃС‚СЊ {format_price(cost)} вЂ” "
                f"РїСЂРёР±С‹Р»СЊ {format_price(profit)}"
            )
        else:
            item_profits.append(
                f"- {name} вЂ” РїСЂРѕРґР°РЅРѕ {qty:.2f} {unit} вЂ” "
                f"РІС‹СЂСѓС‡РєР° {format_price(total_rev)} вЂ” "
                f"вљ пёЏ РЎРµР±РµСЃС‚РѕРёРјРѕСЃС‚СЊ РЅРµ Р·Р°РґР°РЅР°"
            )

    lines.extend(item_profits)

    items_profit = total_revenue - total_cost
    lines.append(
        f"\nРС‚РѕРіРѕ РїРѕ С‚РѕРІР°СЂР°Рј: РІС‹СЂСѓС‡РєР° {format_price(total_revenue)} вЂ” "
        f"СЃРµР±РµСЃС‚РѕРёРјРѕСЃС‚СЊ {format_price(total_cost)} вЂ” "
        f"РїСЂРёР±С‹Р»СЊ {format_price(items_profit)}"
    )

    delivery_sum = sum(
        (o.delivery_price for o in orders_list), Decimal("0")
    )
    delivery_discounts = sum(
        (o.delivery_discount for o in orders_list), Decimal("0")
    )
    lines.append(
        f"\nР”РѕСЃС‚Р°РІРєР°:\n- РЎРѕР±СЂР°РЅРѕ Р·Р° РґРѕСЃС‚Р°РІРєСѓ: {format_price(delivery_sum)}"
    )

    promo_items_discount = sum(
        (o.items_discount for o in orders_list), Decimal("0")
    )
    promo_delivery_discount = sum(
        (o.delivery_discount for o in orders_list), Decimal("0")
    )
    lines.append(
        f"\nРџСЂРѕРјРѕРєРѕРґС‹ (СЂР°СЃС…РѕРґС‹):\n"
        f"- РЎРєРёРґРєРё РЅР° С‚РѕРІР°СЂС‹: в€’{format_price(promo_items_discount)}\n"
        f"- РЎРєРёРґРєРё РЅР° РґРѕСЃС‚Р°РІРєСѓ: в€’{format_price(promo_delivery_discount)}\n"
        f"- РС‚РѕРіРѕ СЃРєРёРґРѕРє: в€’{format_price(promo_items_discount + promo_delivery_discount)}"
    )

    payment_extras = sum(
        (o.payment_extra for o in orders_list), Decimal("0")
    )
    lines.append(
        f"\nРќР°РґР±Р°РІРєРё Р·Р° РѕРїР»Р°С‚Сѓ:\n- РЎРѕР±СЂР°РЅРѕ: +{format_price(payment_extras)}"
    )

    net_profit = (
        items_profit
        + (delivery_sum - delivery_discounts)
        + payment_extras
        - promo_items_discount
        - promo_delivery_discount
    )

    subscription_revenue = await session.execute(
        select(func.sum(SubscriptionPayment.amount)).where(
            SubscriptionPayment.status == PaymentStatus.confirmed,
        )
    )
    sub_rev = subscription_revenue.scalar() or Decimal("0")
    if sub_rev > 0:
        lines.append(f"\nРџРѕРґРїРёСЃРєРё: +{format_price(sub_rev)}")
        net_profit += sub_rev

    lines.append("\n" + "в•ђ" * 35)
    lines.append(f"Р§РРЎРўРђРЇ РџР РР‘Р«Р›Р¬: {format_price(net_profit)}")
    lines.append("в•ђ" * 35)

    return "\n".join(lines)


async def generate_subscription_report(
    session: AsyncSession,
) -> str:
    lines = [
        f"{'РўР°СЂРёС„':<20} {'РђРєС‚РёРІРЅС‹С…':<10} {'РќРѕРІС‹С…':<8} {'РџСЂРѕРґР»РµРЅРёР№':<12} {'Р’С‹СЂСѓС‡РєР°':<12}"
    ]
    lines.append("-" * 62)

    total_active = 0
    total_revenue = Decimal("0")

    for plan in SubscriptionPlan:
        if plan == SubscriptionPlan.trial:
            continue

        active = await session.execute(
            select(func.count(Subscription.id)).where(
                Subscription.plan_type == plan,
                Subscription.status.in_(
                    [SubscriptionStatus.active, SubscriptionStatus.suspended]
                ),
            )
        )
        active_count = active.scalar() or 0

        revenue = await session.execute(
            select(func.sum(SubscriptionPayment.amount)).where(
                SubscriptionPayment.status == PaymentStatus.confirmed,
                SubscriptionPayment.subscription_id.in_(
                    select(Subscription.id).where(
                        Subscription.plan_type == plan
                    )
                ),
            )
        )
        rev = revenue.scalar() or Decimal("0")

        plan_label = {
            SubscriptionPlan.monthly: "РњРµСЃСЏС‡РЅС‹Р№",
            SubscriptionPlan.quarterly: "РљРІР°СЂС‚Р°Р»СЊРЅС‹Р№",
            SubscriptionPlan.halfyear: "РџРѕР»СѓРіРѕРґРѕРІРѕР№",
            SubscriptionPlan.yearly: "Р“РѕРґРѕРІРѕР№",
        }.get(plan, plan.value)

        new_count = 0
        renewal_count = 0

        lines.append(
            f"{plan_label:<20} {active_count:<10} {new_count:<8} "
            f"{renewal_count:<12} {format_price(rev):<12}"
        )
        total_active += active_count
        total_revenue += rev

    lines.append("-" * 62)
    lines.append(
        f"{'РС‚РѕРіРѕ':<20} {total_active:<10} {'':<8} {'':<12} {format_price(total_revenue):<12}"
    )

    return "\n".join(lines)

