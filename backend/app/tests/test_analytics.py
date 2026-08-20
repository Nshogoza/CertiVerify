from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.tests.factories import make_certificate, make_organization, make_user
from app.tests.utils import auth_headers


async def test_organization_dashboard_counts_certificates(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-an@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    await make_certificate(db_session, organization_id=org.id, created_by=admin.id, recipient_email="a@example.com")
    revoked = await make_certificate(
        db_session, organization_id=org.id, created_by=admin.id, recipient_email="b@example.com"
    )

    await client.post(f"/api/v1/certificates/{revoked.id}/revoke", json={"reason": "test"}, headers=auth_headers(admin))

    response = await client.get(f"/api/v1/analytics/organizations/{org.id}", headers=auth_headers(admin))
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["certificates_issued"] == 2
    assert body["active_certificates"] == 1
    assert body["revoked_certificates"] == 1


async def test_organization_dashboard_forbidden_for_other_org_staff(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-an2@example.com")
    org_a = await make_organization(db_session, created_by=admin.id)
    org_b = await make_organization(db_session, created_by=admin.id)
    staff_a = await make_user(
        db_session, role=UserRole.ORGANIZATION, organization_id=org_a.id, email="staffa2@example.com"
    )

    response = await client.get(f"/api/v1/analytics/organizations/{org_b.id}", headers=auth_headers(staff_a))
    assert response.status_code == 403


async def test_admin_dashboard_requires_admin_role(client: AsyncClient, db_session: AsyncSession) -> None:
    recipient = await make_user(db_session, role=UserRole.RECIPIENT, email="recip-an@example.com")

    response = await client.get("/api/v1/analytics/admin", headers=auth_headers(recipient))
    assert response.status_code == 403


async def test_admin_dashboard_totals(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-an3@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    await make_certificate(db_session, organization_id=org.id, created_by=admin.id)

    response = await client.get("/api/v1/analytics/admin", headers=auth_headers(admin))
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["total_certificates"] >= 1
    assert body["total_organizations"] >= 1
    assert body["total_users"] >= 1
