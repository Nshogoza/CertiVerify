"""Public certificate verification — the platform's core trust feature.

No authentication. Every request (successful or not) is logged to
`verification_logs` for abuse detection and analytics. The four possible
results are computed live rather than relying solely on the stored `status`
column, so an expiry date that has silently passed is still caught even if no
background job has swept it.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import CertificateStatus, VerificationResult
from app.repositories.certificate_repository import CertificateRepository
from app.repositories.certificate_revocation_repository import CertificateRevocationRepository
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.verification_log_repository import VerificationLogRepository
from app.schemas.verification import VerificationResponse


class VerificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.certificates = CertificateRepository(db)
        self.organizations = OrganizationRepository(db)
        self.revocations = CertificateRevocationRepository(db)
        self.logs = VerificationLogRepository(db)

    async def verify(
        self,
        *,
        certificate_id: uuid.UUID,
        token: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> VerificationResponse:
        certificate = await self.certificates.get_by_verification_token(certificate_id, token)

        if certificate is None:
            await self.logs.create(
                result=VerificationResult.INVALID,
                requested_certificate_id=str(certificate_id),
                certificate_id=None,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            return VerificationResponse(result=VerificationResult.INVALID)

        revocation_reason: str | None = None
        if certificate.status == CertificateStatus.REVOKED:
            result = VerificationResult.REVOKED
            await self.db.refresh(certificate, attribute_names=["revocations"])
            if certificate.revocations:
                revocation_reason = certificate.revocations[0].reason
        elif certificate.expiry_date is not None and certificate.expiry_date < date.today():
            result = VerificationResult.EXPIRED
        else:
            result = VerificationResult.VALID

        await self.logs.create(
            result=result,
            requested_certificate_id=str(certificate_id),
            certificate_id=certificate.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        organization = await self.organizations.get_by_id(certificate.organization_id)

        return VerificationResponse(
            result=result,
            certificate_id=certificate.id,
            certificate_title=certificate.title,
            recipient_name=certificate.recipient_name,
            organization_name=organization.name if organization else None,
            issue_date=certificate.issue_date,
            expiry_date=certificate.expiry_date,
            revocation_reason=revocation_reason,
        )
