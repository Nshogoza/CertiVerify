"""Dashboard analytics for organizations and platform admins.

Monthly series use Postgres `date_trunc`, which keeps the aggregation in the
database rather than pulling raw rows into Python — the right tradeoff once
certificate/user volume grows past a trivial size.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.certificate import Certificate
from app.models.enums import CertificateStatus
from app.models.organization import Organization
from app.models.user import User
from app.repositories.certificate_repository import CertificateRepository
from app.repositories.verification_log_repository import VerificationLogRepository
from app.schemas.analytics import AdminDashboardResponse, MonthlyCount, OrganizationDashboardResponse


async def _monthly_series(db: AsyncSession, column, *, where_clause=None) -> list[MonthlyCount]:
    stmt = select(func.date_trunc("month", column).label("month"), func.count()).group_by("month").order_by("month")
    if where_clause is not None:
        stmt = stmt.where(where_clause)
    rows = (await db.execute(stmt)).all()
    return [MonthlyCount(month=month.strftime("%Y-%m"), count=count) for month, count in rows]


class AnalyticsService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.certificates = CertificateRepository(db)
        self.verification_logs = VerificationLogRepository(db)

    async def organization_dashboard(self, organization_id: uuid.UUID) -> OrganizationDashboardResponse:
        status_counts = await self.certificates.count_by_status(organization_id=organization_id)

        cert_ids_stmt = select(Certificate.id).where(Certificate.organization_id == organization_id)
        certificate_ids = list((await self.db.execute(cert_ids_stmt)).scalars().all())

        total_verifications = await self.verification_logs.total_count(certificate_ids=certificate_ids)

        monthly = await _monthly_series(
            self.db, Certificate.created_at, where_clause=Certificate.organization_id == organization_id
        )

        return OrganizationDashboardResponse(
            certificates_issued=sum(status_counts.values()),
            active_certificates=status_counts.get(CertificateStatus.ACTIVE.value, 0),
            revoked_certificates=status_counts.get(CertificateStatus.REVOKED.value, 0),
            expired_certificates=status_counts.get(CertificateStatus.EXPIRED.value, 0),
            verification_requests=total_verifications,
            monthly_certificates_issued=monthly,
        )

    async def admin_dashboard(self) -> AdminDashboardResponse:
        total_users = (await self.db.execute(select(func.count()).select_from(User))).scalar_one()
        total_organizations = (await self.db.execute(select(func.count()).select_from(Organization))).scalar_one()
        total_certificates = (await self.db.execute(select(func.count()).select_from(Certificate))).scalar_one()

        verification_breakdown = await self.verification_logs.count_by_result()
        total_verifications = sum(verification_breakdown.values())

        monthly_certificates = await _monthly_series(self.db, Certificate.created_at)
        monthly_users = await _monthly_series(self.db, User.created_at)

        return AdminDashboardResponse(
            total_users=total_users,
            total_organizations=total_organizations,
            total_certificates=total_certificates,
            total_verification_requests=total_verifications,
            verification_results_breakdown=verification_breakdown,
            monthly_certificates_issued=monthly_certificates,
            monthly_new_users=monthly_users,
        )
