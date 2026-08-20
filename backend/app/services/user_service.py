from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.common import PaginationParams
from app.security.password import hash_password, verify_password
from app.services.audit_service import AuditService


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)
        self.audit = AuditService(db)

    async def get(self, user_id: uuid.UUID) -> User:
        user = await self.users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return user

    async def list(
        self, params: PaginationParams, *, role: UserRole | None = None, organization_id: uuid.UUID | None = None
    ) -> tuple[list[User], int]:
        return await self.users.list_paginated(params, role=role, organization_id=organization_id)

    async def update_profile(self, user: User, *, full_name: str | None) -> User:
        if full_name is not None:
            user.full_name = full_name
        await self.db.flush()
        await self.audit.log(
            action=AuditAction.USER_UPDATED, user_id=user.id, entity_type="user", entity_id=str(user.id)
        )
        return user

    async def change_password(self, user: User, *, current_password: str, new_password: str) -> None:
        if not verify_password(current_password, user.hashed_password):
            raise UnauthorizedError("Current password is incorrect.")

        await self.users.set_password(user, hash_password(new_password))
        await self.refresh_tokens.revoke_all_for_user(user.id)
        await self.audit.log(
            action=AuditAction.USER_UPDATED, user_id=user.id, entity_type="user", entity_id=str(user.id)
        )

    async def admin_create(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        role: UserRole,
        organization_id: uuid.UUID | None,
        created_by: User,
    ) -> User:
        if await self.users.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists.")

        user = await self.users.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role,
            organization_id=organization_id,
            is_active=True,
            is_verified=False,
        )
        await self.audit.log(
            action=AuditAction.ADMIN_ACTION,
            user_id=created_by.id,
            entity_type="user",
            entity_id=str(user.id),
            metadata={"action": "create_user"},
        )
        return user

    async def admin_update(
        self,
        user_id: uuid.UUID,
        *,
        full_name: str | None,
        is_active: bool | None,
        role: UserRole | None,
        organization_id: uuid.UUID | None,
        updated_by: User,
    ) -> User:
        user = await self.get(user_id)

        if full_name is not None:
            user.full_name = full_name
        if is_active is not None:
            user.is_active = is_active
        if role is not None:
            user.role = role
        if organization_id is not None:
            user.organization_id = organization_id

        await self.db.flush()
        await self.audit.log(
            action=AuditAction.ADMIN_ACTION,
            user_id=updated_by.id,
            entity_type="user",
            entity_id=str(user.id),
            metadata={"action": "update_user"},
        )
        return user
