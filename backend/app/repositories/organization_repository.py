from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organization import Organization
from app.repositories.base import paginate
from app.schemas.common import PaginationParams


class OrganizationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        return await self.db.get(Organization, organization_id)

    async def get_by_slug(self, slug: str) -> Organization | None:
        stmt = select(Organization).where(Organization.slug == slug)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create(
        self, *, name: str, slug: str, description: str | None, website: str | None, created_by: uuid.UUID
    ) -> Organization:
        org = Organization(name=name, slug=slug, description=description, website=website, created_by=created_by)
        self.db.add(org)
        await self.db.flush()
        return org

    async def list_paginated(self, params: PaginationParams) -> tuple[list[Organization], int]:
        stmt = select(Organization)
        return await paginate(
            self.db,
            stmt,
            params,
            search_columns=[Organization.name, Organization.slug],
            sortable_columns={"created_at": Organization.created_at, "name": Organization.name},
            default_sort_column=Organization.created_at,
        )
