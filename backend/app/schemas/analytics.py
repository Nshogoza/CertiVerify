from __future__ import annotations

from pydantic import BaseModel


class MonthlyCount(BaseModel):
    month: str  # "YYYY-MM"
    count: int


class OrganizationDashboardResponse(BaseModel):
    certificates_issued: int
    active_certificates: int
    revoked_certificates: int
    expired_certificates: int
    verification_requests: int
    monthly_certificates_issued: list[MonthlyCount]


class AdminDashboardResponse(BaseModel):
    total_users: int
    total_organizations: int
    total_certificates: int
    total_verification_requests: int
    verification_results_breakdown: dict[str, int]
    monthly_certificates_issued: list[MonthlyCount]
    monthly_new_users: list[MonthlyCount]
