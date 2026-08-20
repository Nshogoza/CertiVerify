from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationParams, pagination_params
from app.schemas.organization import OrganizationCreate, OrganizationResponse, OrganizationUpdate
from app.schemas.user import OrganizationStaffInviteRequest, UserResponse
from app.security.dependencies import get_current_user, require_role, require_same_organization
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=DataResponse[OrganizationResponse], status_code=201)
async def create_organization(
    payload: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
) -> DataResponse:
    service = OrganizationService(db)
    org = await service.create(
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        website=payload.website,
        created_by=current_user,
    )
    return DataResponse(data=OrganizationResponse.model_validate(org))


@router.get("", response_model=PaginatedResponse[OrganizationResponse])
async def list_organizations(
    params: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.ADMIN)),
) -> PaginatedResponse:
    service = OrganizationService(db)
    items, total = await service.list(params)
    return PaginatedResponse.build(
        [OrganizationResponse.model_validate(item) for item in items],
        page=params.page,
        page_size=params.page_size,
        total_items=total,
    )


@router.get("/{organization_id}", response_model=DataResponse[OrganizationResponse])
async def get_organization(
    organization_id: uuid.UUID, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
) -> DataResponse:
    require_same_organization(organization_id, current_user)
    service = OrganizationService(db)
    org = await service.get(organization_id)
    return DataResponse(data=OrganizationResponse.model_validate(org))


@router.patch("/{organization_id}", response_model=DataResponse[OrganizationResponse])
async def update_organization(
    organization_id: uuid.UUID,
    payload: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZATION)),
) -> DataResponse:
    require_same_organization(organization_id, current_user)
    service = OrganizationService(db)
    org = await service.update(
        organization_id,
        name=payload.name,
        description=payload.description,
        website=payload.website,
        logo_url=payload.logo_url,
        is_active=payload.is_active if current_user.role == UserRole.ADMIN else None,
        updated_by=current_user,
    )
    return DataResponse(data=OrganizationResponse.model_validate(org))


@router.post("/{organization_id}/staff", response_model=DataResponse[UserResponse], status_code=201)
async def invite_staff(
    organization_id: uuid.UUID,
    payload: OrganizationStaffInviteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZATION)),
) -> DataResponse:
    require_same_organization(organization_id, current_user)
    service = OrganizationService(db)
    staff = await service.invite_staff(
        organization_id,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        invited_by=current_user,
    )
    return DataResponse(data=UserResponse.model_validate(staff))
