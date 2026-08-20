from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.certificate import Certificate
from app.models.enums import CertificateStatus
from app.repositories.base import paginate
from app.schemas.common import PaginationParams


class CertificateRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, certificate_id: uuid.UUID) -> Certificate | None:
        return await self.db.get(Certificate, certificate_id)

    async def get_by_verification_token(self, certificate_id: uuid.UUID, verification_token: str) -> Certificate | None:
        stmt = select(Certificate).where(
            Certificate.id == certificate_id, Certificate.verification_token == verification_token
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create(
        self,
        *,
        organization_id: uuid.UUID,
        recipient_name: str,
        recipient_email: str,
        title: str,
        description: str | None,
        issue_date: date,
        expiry_date: date | None,
        created_by: uuid.UUID,
        recipient_id: uuid.UUID | None = None,
    ) -> Certificate:
        certificate = Certificate(
            organization_id=organization_id,
            recipient_id=recipient_id,
            recipient_name=recipient_name,
            recipient_email=recipient_email,
            title=title,
            description=description,
            issue_date=issue_date,
            expiry_date=expiry_date,
            created_by=created_by,
        )
        self.db.add(certificate)
        await self.db.flush()
        return certificate

    async def list_paginated(
        self,
        params: PaginationParams,
        *,
        organization_id: uuid.UUID | None = None,
        recipient_email: str | None = None,
        status: CertificateStatus | None = None,
    ) -> tuple[list[Certificate], int]:
        stmt = select(Certificate)
        if organization_id is not None:
            stmt = stmt.where(Certificate.organization_id == organization_id)
        if recipient_email is not None:
            stmt = stmt.where(Certificate.recipient_email == recipient_email.lower())
        if status is not None:
            stmt = stmt.where(Certificate.status == status)

        return await paginate(
            self.db,
            stmt,
            params,
            search_columns=[Certificate.recipient_name, Certificate.title, Certificate.recipient_email],
            sortable_columns={
                "created_at": Certificate.created_at,
                "issue_date": Certificate.issue_date,
                "title": Certificate.title,
            },
            default_sort_column=Certificate.created_at,
        )

    async def count_by_status(self, *, organization_id: uuid.UUID | None = None) -> dict[str, int]:
        from sqlalchemy import func

        stmt = select(Certificate.status, func.count()).group_by(Certificate.status)
        if organization_id is not None:
            stmt = stmt.where(Certificate.organization_id == organization_id)
        rows = (await self.db.execute(stmt)).all()
        return {status.value: count for status, count in rows}

    async def set_generated_assets(self, certificate: Certificate, *, qr_code_path: str, pdf_path: str) -> None:
        certificate.qr_code_path = qr_code_path
        certificate.pdf_path = pdf_path
        await self.db.flush()
