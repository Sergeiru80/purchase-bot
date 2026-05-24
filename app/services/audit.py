from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AuditLog, AuditAction


async def log_audit(
    session: AsyncSession,
    table_name: str,
    record_id: int,
    action: AuditAction,
    performed_by: Optional[int] = None,
    old_values: Optional[dict] = None,
    new_values: Optional[dict] = None,
) -> AuditLog:
    log = AuditLog(
        table_name=table_name,
        record_id=record_id,
        action=action,
        performed_by=performed_by,
        old_values=old_values,
        new_values=new_values,
        created_at=datetime.utcnow(),
    )
    session.add(log)
    await session.commit()
    return log

