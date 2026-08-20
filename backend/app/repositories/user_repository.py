from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.models.user import User
from app.repositories.base import paginate
from app.schemas.common import PaginationParams


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create(
        self,
        *,
        email: str,
        hashed_password: str,
        full_name: str,
        role: UserRole,
        organization_id: uuid.UUID | None = None,
        is_active: bool = True,
        is_verified: bool = False,
    ) -> User:
        user = User(
            email=email.lower(),
            hashed_password=hashed_password,
            full_name=full_name,
            role=role,
            organization_id=organization_id,
            is_active=is_active,
            is_verified=is_verified,
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def list_paginated(
        self, params: PaginationParams, *, role: UserRole | None = None, organization_id: uuid.UUID | None = None
    ) -> tuple[list[User], int]:
        stmt = select(User)
        if role is not None:
            stmt = stmt.where(User.role == role)
        if organization_id is not None:
            stmt = stmt.where(User.organization_id == organization_id)

        return await paginate(
            self.db,
            stmt,
            params,
            search_columns=[User.email, User.full_name],
            sortable_columns={"created_at": User.created_at, "email": User.email, "full_name": User.full_name},
            default_sort_column=User.created_at,
        )

    async def register_failed_login(self, user: User, *, max_attempts: int, lockout_minutes: int) -> None:
        from datetime import timedelta

        from app.models.base import utcnow

        user.failed_login_attempts += 1
        if user.failed_login_attempts >= max_attempts:
            user.locked_until = utcnow() + timedelta(minutes=lockout_minutes)
        await self.db.flush()

    async def register_successful_login(self, user: User) -> None:
        from app.models.base import utcnow

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = utcnow()
        await self.db.flush()

    async def set_password(self, user: User, hashed_password: str) -> None:
        user.hashed_password = hashed_password
        await self.db.flush()

    async def mark_verified(self, user: User) -> None:
        user.is_verified = True
        await self.db.flush()
