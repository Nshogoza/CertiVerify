from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import AuditAction, UserRole
from app.models.organization import Organization
from app.models.user import User
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.common import PaginationParams
from app.security.password import hash_password
from app.services.audit_service import AuditService


class OrganizationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.orgs = OrganizationRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    async def create(
        self, *, name: str, slug: str, description: str | None, website: str | None, created_by: User
    ) -> Organization:
        if await self.orgs.get_by_slug(slug) is not None:
            raise ConflictError("An organization with this slug already exists.")

        org = await self.orgs.create(
            name=name, slug=slug, description=description, website=website, created_by=created_by.id
        )
        await self.audit.log(
            action=AuditAction.ORGANIZATION_CREATED,
            user_id=created_by.id,
            entity_type="organization",
            entity_id=str(org.id),
        )
        return org

    async def get(self, organization_id: uuid.UUID) -> Organization:
        org = await self.orgs.get_by_id(organization_id)
        if org is None:
            raise NotFoundError("Organization not found.")
        return org

    async def list(self, params: PaginationParams) -> tuple[list[Organization], int]:
        return await self.orgs.list_paginated(params)

    async def update(
        self,
        organization_id: uuid.UUID,
        *,
        name: str | None,
        description: str | None,
        website: str | None,
        logo_url: str | None,
        is_active: bool | None,
        updated_by: User,
    ) -> Organization:
        org = await self.get(organization_id)

        if name is not None:
            org.name = name
        if description is not None:
            org.description = description
        if website is not None:
            org.website = website
        if logo_url is not None:
            org.logo_url = logo_url
        if is_active is not None:
            org.is_active = is_active

        await self.db.flush()
        await self.audit.log(
            action=AuditAction.ORGANIZATION_UPDATED,
            user_id=updated_by.id,
            entity_type="organization",
            entity_id=str(org.id),
        )
        return org

    async def invite_staff(
        self, organization_id: uuid.UUID, *, email: str, password: str, full_name: str, invited_by: User
    ) -> User:
        await self.get(organization_id)  # 404s if the org doesn't exist

        if await self.users.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists.")

        staff = await self.users.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole.ORGANIZATION,
            organization_id=organization_id,
            is_active=True,
            is_verified=False,
        )
        await self.audit.log(
            action=AuditAction.USER_REGISTERED,
            user_id=invited_by.id,
            entity_type="user",
            entity_id=str(staff.id),
            metadata={"invited_to_organization": str(organization_id)},
        )
        return staff
