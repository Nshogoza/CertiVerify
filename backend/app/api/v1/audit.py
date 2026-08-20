from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.repositories.audit_log_repository import AuditLogRepository
from app.schemas.audit import AuditLogResponse
from app.schemas.common import PaginatedResponse, PaginationParams, pagination_params
from app.security.dependencies import require_role

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    params: PaginationParams = Depends(pagination_params),
    user_id: uuid.UUID | None = None,
    action: AuditAction | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.ADMIN)),
) -> PaginatedResponse:
    repo = AuditLogRepository(db)
    items, total = await repo.list_paginated(params, user_id=user_id, action=action)
    return PaginatedResponse.build(
        [AuditLogResponse.model_validate(item) for item in items],
        page=params.page,
        page_size=params.page_size,
        total_items=total,
    )
