from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.models.certificate import Certificate
from app.models.enums import AuditAction, CertificateStatus, UserRole
from app.models.user import User
from app.repositories.certificate_repository import CertificateRepository
from app.repositories.certificate_revocation_repository import CertificateRevocationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.common import PaginationParams
from app.services.audit_service import AuditService


class CertificateService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.certificates = CertificateRepository(db)
        self.revocations = CertificateRevocationRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)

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
        created_by: User,
    ) -> Certificate:
        recipient = await self.users.get_by_email(recipient_email)

        certificate = await self.certificates.create(
            organization_id=organization_id,
            recipient_name=recipient_name,
            recipient_email=recipient_email,
            title=title,
            description=description,
            issue_date=issue_date,
            expiry_date=expiry_date,
            created_by=created_by.id,
            recipient_id=recipient.id if recipient else None,
        )
        await self.audit.log(
            action=AuditAction.CERTIFICATE_CREATED,
            user_id=created_by.id,
            entity_type="certificate",
            entity_id=str(certificate.id),
            metadata={"organization_id": str(organization_id)},
        )

        # Asset generation is intentionally NOT queued here. The Celery worker
        # is a separate process reading the same Postgres database — if it
        # picked up the task before this request's transaction commits, it
        # would find no row. The router queues it via BackgroundTasks instead,
        # which FastAPI only runs after the response (and therefore the
        # commit in `get_db`'s teardown) has completed.
        return certificate

    async def get(self, certificate_id: uuid.UUID) -> Certificate:
        certificate = await self.certificates.get_by_id(certificate_id)
        if certificate is None:
            raise NotFoundError("Certificate not found.")
        return certificate

    async def get_for_viewer(self, certificate_id: uuid.UUID, viewer: User) -> Certificate:
        certificate = await self.get(certificate_id)
        self._authorize_view(certificate, viewer)
        return certificate

    async def list_for_viewer(
        self, params: PaginationParams, viewer: User, *, status: CertificateStatus | None
    ) -> tuple[list[Certificate], int]:
        if viewer.role == UserRole.ADMIN:
            return await self.certificates.list_paginated(params, status=status)
        if viewer.role == UserRole.ORGANIZATION:
            return await self.certificates.list_paginated(params, organization_id=viewer.organization_id, status=status)
        return await self.certificates.list_paginated(params, recipient_email=viewer.email, status=status)

    async def update(
        self,
        certificate_id: uuid.UUID,
        *,
        title: str | None,
        description: str | None,
        expiry_date: date | None,
        updated_by: User,
    ) -> Certificate:
        certificate = await self.get(certificate_id)
        self._authorize_manage(certificate, updated_by)

        if certificate.status != CertificateStatus.ACTIVE:
            raise ConflictError("Only active certificates can be edited.")

        if expiry_date is not None and expiry_date < certificate.issue_date:
            # The create-time invariant (CertificateCreate's model_validator)
            # only sees fields on that one request, so it can't stop this —
            # edits carry expiry_date alone, checked here against the
            # certificate's own (immutable) issue_date instead.
            raise ValidationAppError("expiry_date cannot be before the certificate's issue_date.")

        if title is not None:
            certificate.title = title
        if description is not None:
            certificate.description = description
        if expiry_date is not None:
            certificate.expiry_date = expiry_date

        await self.db.flush()
        await self.audit.log(
            action=AuditAction.CERTIFICATE_UPDATED,
            user_id=updated_by.id,
            entity_type="certificate",
            entity_id=str(certificate.id),
        )
        return certificate

    async def revoke(self, certificate_id: uuid.UUID, *, reason: str, revoked_by: User) -> Certificate:
        certificate = await self.get(certificate_id)
        self._authorize_manage(certificate, revoked_by)

        if certificate.status == CertificateStatus.REVOKED:
            raise ConflictError("Certificate is already revoked.")

        certificate.status = CertificateStatus.REVOKED
        await self.revocations.create(certificate_id=certificate.id, revoked_by=revoked_by.id, reason=reason)
        await self.db.flush()
        await self.audit.log(
            action=AuditAction.CERTIFICATE_REVOKED,
            user_id=revoked_by.id,
            entity_type="certificate",
            entity_id=str(certificate.id),
            metadata={"reason": reason},
        )
        return certificate

    def _authorize_view(self, certificate: Certificate, viewer: User) -> None:
        if viewer.role == UserRole.ADMIN:
            return
        if viewer.role == UserRole.ORGANIZATION and viewer.organization_id == certificate.organization_id:
            return
        if viewer.role == UserRole.RECIPIENT and viewer.email == certificate.recipient_email:
            return
        raise ForbiddenError("You do not have access to this certificate.")

    def _authorize_manage(self, certificate: Certificate, actor: User) -> None:
        if actor.role == UserRole.ADMIN:
            return
        if actor.role == UserRole.ORGANIZATION and actor.organization_id == certificate.organization_id:
            return
        raise ForbiddenError("You do not have permission to manage this certificate.")
