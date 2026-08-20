from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.analytics import AdminDashboardResponse, OrganizationDashboardResponse
from app.schemas.common import DataResponse
from app.security.dependencies import require_role, require_same_organization
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/organizations/{organization_id}", response_model=DataResponse[OrganizationDashboardResponse])
async def get_organization_dashboard(
    organization_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZATION)),
) -> DataResponse:
    require_same_organization(organization_id, current_user)
    service = AnalyticsService(db)
    dashboard = await service.organization_dashboard(organization_id)
    return DataResponse(data=dashboard)


@router.get("/admin", response_model=DataResponse[AdminDashboardResponse])
async def get_admin_dashboard(
    db: AsyncSession = Depends(get_db), _: User = Depends(require_role(UserRole.ADMIN))
) -> DataResponse:
    service = AnalyticsService(db)
    dashboard = await service.admin_dashboard()
    return DataResponse(data=dashboard)
