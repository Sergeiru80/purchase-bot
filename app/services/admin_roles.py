from __future__ import annotations

from app.database.models import AdminRole


def check_admin_role(user, required_role: AdminRole) -> bool:
    if not user or not user.is_admin:
        return False
    if user.admin_role == AdminRole.super:
        return True
    if required_role == AdminRole.readonly:
        return user.admin_role in (AdminRole.manager, AdminRole.readonly)
    if required_role == AdminRole.manager:
        return user.admin_role == AdminRole.manager
    return False


def is_super_admin(user) -> bool:
    return user and user.is_admin and user.admin_role == AdminRole.super


def is_manager_or_super(user) -> bool:
    return user and user.is_admin and user.admin_role in (
        AdminRole.super, AdminRole.manager
    )


def can_edit_orders(user) -> bool:
    return is_manager_or_super(user)


def can_manage_admins(user) -> bool:
    return is_super_admin(user)

