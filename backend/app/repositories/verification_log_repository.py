from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.verification_log import VerificationLog


class VerificationLogRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        result,
        requested_certificate_id: str,
        certificate_id: uuid.UUID | None,
        ip_address: str | None,
        user_agent: str | None,
    ) -> VerificationLog:
        entry = VerificationLog(
            result=result,
            requested_certificate_id=requested_certificate_id,
            certificate_id=certificate_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(entry)
        await self.db.flush()
        return entry

    async def count_by_result(self, *, certificate_ids: list[uuid.UUID] | None = None) -> dict[str, int]:
        stmt = select(VerificationLog.result, func.count()).group_by(VerificationLog.result)
        if certificate_ids is not None:
            stmt = stmt.where(VerificationLog.certificate_id.in_(certificate_ids))
        rows = (await self.db.execute(stmt)).all()
        return {result.value: count for result, count in rows}

    async def total_count(self, *, certificate_ids: list[uuid.UUID] | None = None) -> int:
        stmt = select(func.count()).select_from(VerificationLog)
        if certificate_ids is not None:
            stmt = stmt.where(VerificationLog.certificate_id.in_(certificate_ids))
        return (await self.db.execute(stmt)).scalar_one()
