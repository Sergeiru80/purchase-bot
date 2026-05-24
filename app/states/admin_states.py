from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class ProductAddStates(StatesGroup):
    waiting_for_photo = State()
    waiting_for_name = State()
    waiting_for_price = State()
    waiting_for_unit = State()
    waiting_for_activate = State()


class ProductEditStates(StatesGroup):
    selecting_product = State()
    waiting_for_field = State()
    waiting_for_new_value = State()


class PromoCreateStates(StatesGroup):
    waiting_for_code = State()
    waiting_for_type = State()
    waiting_for_value = State()
    waiting_for_applies_to = State()
    waiting_for_category = State()
    waiting_for_product = State()
    waiting_for_min_sum = State()
    waiting_for_max_discount = State()
    waiting_for_usage_type = State()
    waiting_for_usage_limit = State()
    waiting_for_start_date = State()
    waiting_for_end_date = State()


class DeliveryCategoryStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_tariff_type = State()
    waiting_for_value = State()


class AssignCategoryStates(StatesGroup):
    waiting_for_user = State()
    waiting_for_category = State()


class PaymentMethodStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_surcharge_type = State()
    waiting_for_value = State()
    waiting_for_applies_to = State()
    waiting_for_min_sum = State()
    waiting_for_max_surcharge = State()


class CustomQuantityState(StatesGroup):
    waiting_for_quantity = State()

