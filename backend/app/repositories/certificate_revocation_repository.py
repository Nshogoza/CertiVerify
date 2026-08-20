from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.certificate_revocation import CertificateRevocation


class CertificateRevocationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, *, certificate_id: uuid.UUID, revoked_by: uuid.UUID, reason: str) -> CertificateRevocation:
        revocation = CertificateRevocation(certificate_id=certificate_id, revoked_by=revoked_by, reason=reason)
        self.db.add(revocation)
        await self.db.flush()
        return revocation
