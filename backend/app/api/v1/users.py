from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationParams, pagination_params
from app.schemas.user import (
    AdminCreateUserRequest,
    AdminUpdateUserRequest,
    ChangePasswordRequest,
    UserProfileUpdate,
    UserResponse,
)
from app.security.dependencies import get_current_user, require_role
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=DataResponse[UserResponse])
async def get_my_profile(current_user: User = Depends(get_current_user)) -> DataResponse:
    return DataResponse(data=UserResponse.model_validate(current_user))


@router.patch("/me", response_model=DataResponse[UserResponse])
async def update_my_profile(
    payload: UserProfileUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
) -> DataResponse:
    service = UserService(db)
    user = await service.update_profile(current_user, full_name=payload.full_name)
    return DataResponse(data=UserResponse.model_validate(user))


@router.post("/me/change-password", response_model=DataResponse[dict])
async def change_my_password(
    payload: ChangePasswordRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
) -> DataResponse:
    service = UserService(db)
    await service.change_password(
        current_user, current_password=payload.current_password, new_password=payload.new_password
    )
    return DataResponse(data={"message": "Password changed successfully."})


@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    params: PaginationParams = Depends(pagination_params),
    role: UserRole | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.ADMIN)),
) -> PaginatedResponse:
    service = UserService(db)
    items, total = await service.list(params, role=role)
    return PaginatedResponse.build(
        [UserResponse.model_validate(item) for item in items],
        page=params.page,
        page_size=params.page_size,
        total_items=total,
    )


@router.post("", response_model=DataResponse[UserResponse], status_code=201)
async def admin_create_user(
    payload: AdminCreateUserRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
) -> DataResponse:
    service = UserService(db)
    user = await service.admin_create(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        role=payload.role,
        organization_id=payload.organization_id,
        created_by=current_user,
    )
    return DataResponse(data=UserResponse.model_validate(user))


@router.get("/{user_id}", response_model=DataResponse[UserResponse])
async def get_user(
    user_id: uuid.UUID, db: AsyncSession = Depends(get_db), _: User = Depends(require_role(UserRole.ADMIN))
) -> DataResponse:
    service = UserService(db)
    user = await service.get(user_id)
    return DataResponse(data=UserResponse.model_validate(user))


@router.patch("/{user_id}", response_model=DataResponse[UserResponse])
async def admin_update_user(
    user_id: uuid.UUID,
    payload: AdminUpdateUserRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
) -> DataResponse:
    service = UserService(db)
    user = await service.admin_update(
        user_id,
        full_name=payload.full_name,
        is_active=payload.is_active,
        role=payload.role,
        organization_id=payload.organization_id,
        updated_by=current_user,
    )
    return DataResponse(data=UserResponse.model_validate(user))
