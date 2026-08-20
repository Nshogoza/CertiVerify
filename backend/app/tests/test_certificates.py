from datetime import date

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.tests.factories import make_certificate, make_organization, make_user
from app.tests.utils import auth_headers


async def _make_org_with_staff(db_session: AsyncSession):
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    staff = await make_user(db_session, role=UserRole.ORGANIZATION, organization_id=org.id, email="staff@example.com")
    return org, staff


async def test_org_staff_can_create_certificate(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)

    response = await client.post(
        f"/api/v1/certificates/organizations/{org.id}",
        json={
            "recipient_name": "Jane Doe",
            "recipient_email": "jane@example.com",
            "title": "Python Bootcamp",
            "issue_date": str(date.today()),
        },
        headers=auth_headers(staff),
    )
    assert response.status_code == 201
    body = response.json()["data"]
    assert body["status"] == "ACTIVE"
    assert body["qr_code_path"] is None  # generated asynchronously


async def test_staff_cannot_create_certificate_for_another_organization(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin2@example.com")
    org_a = await make_organization(db_session, created_by=admin.id)
    org_b = await make_organization(db_session, created_by=admin.id)
    staff_a = await make_user(
        db_session, role=UserRole.ORGANIZATION, organization_id=org_a.id, email="staffa@example.com"
    )

    response = await client.post(
        f"/api/v1/certificates/organizations/{org_b.id}",
        json={
            "recipient_name": "Jane Doe",
            "recipient_email": "jane@example.com",
            "title": "Python Bootcamp",
            "issue_date": str(date.today()),
        },
        headers=auth_headers(staff_a),
    )
    assert response.status_code == 403


async def test_recipient_cannot_create_certificate(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin3@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    recipient = await make_user(db_session, role=UserRole.RECIPIENT, email="recip@example.com")

    response = await client.post(
        f"/api/v1/certificates/organizations/{org.id}",
        json={
            "recipient_name": "Jane Doe",
            "recipient_email": "jane@example.com",
            "title": "Python Bootcamp",
            "issue_date": str(date.today()),
        },
        headers=auth_headers(recipient),
    )
    assert response.status_code == 403


async def test_recipient_sees_only_their_own_certificates(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin4@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    await make_certificate(db_session, organization_id=org.id, created_by=admin.id, recipient_email="mine@example.com")
    await make_certificate(
        db_session, organization_id=org.id, created_by=admin.id, recipient_email="someoneelse@example.com"
    )
    recipient = await make_user(db_session, role=UserRole.RECIPIENT, email="mine@example.com")

    response = await client.get("/api/v1/certificates", headers=auth_headers(recipient))
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total_items"] == 1
    assert body["data"][0]["recipient_email"] == "mine@example.com"


async def test_pagination_reports_true_total_across_pages(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    for i in range(5):
        await make_certificate(
            db_session, organization_id=org.id, created_by=staff.id, recipient_email=f"student{i}@example.com"
        )

    response = await client.get("/api/v1/certificates", params={"page": 1, "page_size": 2}, headers=auth_headers(staff))
    assert response.status_code == 200
    body = response.json()
    assert len(body["data"]) == 2
    assert body["meta"]["total_items"] == 5
    assert body["meta"]["total_pages"] == 3


async def test_update_certificate_fields(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)

    response = await client.patch(
        f"/api/v1/certificates/{certificate.id}", json={"title": "Updated Title"}, headers=auth_headers(staff)
    )
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "Updated Title"


async def test_cannot_update_revoked_certificate(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)

    revoke_response = await client.post(
        f"/api/v1/certificates/{certificate.id}/revoke", json={"reason": "Issued in error"}, headers=auth_headers(staff)
    )
    assert revoke_response.status_code == 200

    update_response = await client.patch(
        f"/api/v1/certificates/{certificate.id}", json={"title": "New Title"}, headers=auth_headers(staff)
    )
    assert update_response.status_code == 409


async def test_revoke_certificate_records_reason(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)

    response = await client.post(
        f"/api/v1/certificates/{certificate.id}/revoke",
        json={"reason": "Academic misconduct"},
        headers=auth_headers(staff),
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "REVOKED"


async def test_revoke_already_revoked_certificate_conflicts(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)

    await client.post(
        f"/api/v1/certificates/{certificate.id}/revoke", json={"reason": "First"}, headers=auth_headers(staff)
    )
    response = await client.post(
        f"/api/v1/certificates/{certificate.id}/revoke", json={"reason": "Second"}, headers=auth_headers(staff)
    )
    assert response.status_code == 409
