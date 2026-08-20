"""Dedicated validation coverage — every 422/field-rejection path, kept
separate from the business-flow tests in test_auth.py/test_certificates.py/
test_organizations.py so the two concerns (does the *feature* work, does the
*input validation* actually reject bad input) don't get tangled together."""

from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.tests.factories import make_certificate, make_organization, make_user
from app.tests.utils import auth_headers


# --- Auth -------------------------------------------------------------------


async def test_register_rejects_invalid_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register", json={"email": "not-an-email", "password": "Sup3rSecret!", "full_name": "X"}
    )
    assert response.status_code == 422


async def test_register_rejects_short_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register", json={"email": "valid@example.com", "password": "short", "full_name": "X"}
    )
    assert response.status_code == 422


async def test_register_rejects_missing_full_name(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register", json={"email": "valid@example.com", "password": "Sup3rSecret!", "full_name": ""}
    )
    assert response.status_code == 422


async def test_login_rejects_malformed_email(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/login", json={"email": "not-an-email", "password": "x"})
    assert response.status_code == 422


async def test_login_rejects_missing_password_field(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/login", json={"email": "a@example.com"})
    assert response.status_code == 422


# --- Organizations ------------------------------------------------------------


async def test_create_organization_rejects_missing_name(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-val1@example.com")
    response = await client.post(
        "/api/v1/organizations", json={"name": "", "slug": "acme"}, headers=auth_headers(admin)
    )
    assert response.status_code == 422


async def test_create_organization_rejects_malformed_slug(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-val2@example.com")
    for bad_slug in ["Acme Corp", "acme_corp", "ACME", "-acme", "acme-"]:
        response = await client.post(
            "/api/v1/organizations", json={"name": "Acme", "slug": bad_slug}, headers=auth_headers(admin)
        )
        assert response.status_code == 422, f"expected 422 for slug={bad_slug!r}"


async def test_invite_staff_rejects_short_password(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-val3@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    response = await client.post(
        f"/api/v1/organizations/{org.id}/staff",
        json={"email": "staff@example.com", "password": "short", "full_name": "Staff"},
        headers=auth_headers(admin),
    )
    assert response.status_code == 422


# --- Certificates ---------------------------------------------------------


async def _make_org_with_staff(db_session: AsyncSession):
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-valcert@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    staff = await make_user(
        db_session, role=UserRole.ORGANIZATION, organization_id=org.id, email="staff-valcert@example.com"
    )
    return org, staff


async def test_create_certificate_rejects_missing_required_fields(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    org, staff = await _make_org_with_staff(db_session)
    response = await client.post(
        f"/api/v1/certificates/organizations/{org.id}",
        json={"recipient_name": "Jane Doe"},  # missing recipient_email, title, issue_date
        headers=auth_headers(staff),
    )
    assert response.status_code == 422


async def test_create_certificate_rejects_invalid_recipient_email(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    org, staff = await _make_org_with_staff(db_session)
    response = await client.post(
        f"/api/v1/certificates/organizations/{org.id}",
        json={
            "recipient_name": "Jane Doe",
            "recipient_email": "not-an-email",
            "title": "Bootcamp",
            "issue_date": str(date.today()),
        },
        headers=auth_headers(staff),
    )
    assert response.status_code == 422


async def test_create_certificate_rejects_expiry_before_issue_date(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    org, staff = await _make_org_with_staff(db_session)
    today = date.today()
    response = await client.post(
        f"/api/v1/certificates/organizations/{org.id}",
        json={
            "recipient_name": "Jane Doe",
            "recipient_email": "jane@example.com",
            "title": "Bootcamp",
            "issue_date": str(today),
            "expiry_date": str(today - timedelta(days=1)),
        },
        headers=auth_headers(staff),
    )
    assert response.status_code == 422


async def test_create_certificate_accepts_expiry_on_issue_date(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    today = date.today()
    response = await client.post(
        f"/api/v1/certificates/organizations/{org.id}",
        json={
            "recipient_name": "Jane Doe",
            "recipient_email": "jane@example.com",
            "title": "Bootcamp",
            "issue_date": str(today),
            "expiry_date": str(today),
        },
        headers=auth_headers(staff),
    )
    assert response.status_code == 201


async def test_update_certificate_rejects_expiry_before_its_own_issue_date(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """The create-time model_validator only ever sees one request's fields —
    it cannot stop an *edit* from setting an expiry_date earlier than the
    certificate's own (unchanged) issue_date. That check lives in
    CertificateService.update() instead; this proves it's actually enforced,
    not just assumed because "the schema already checks this somewhere"."""
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)
    assert certificate.issue_date == date.today() - timedelta(days=1)

    response = await client.patch(
        f"/api/v1/certificates/{certificate.id}",
        json={"expiry_date": str(certificate.issue_date - timedelta(days=10))},
        headers=auth_headers(staff),
    )
    assert response.status_code == 422


async def test_update_certificate_accepts_expiry_after_its_issue_date(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)

    response = await client.patch(
        f"/api/v1/certificates/{certificate.id}",
        json={"expiry_date": str(certificate.issue_date + timedelta(days=365))},
        headers=auth_headers(staff),
    )
    assert response.status_code == 200


async def test_revoke_certificate_rejects_empty_reason(client: AsyncClient, db_session: AsyncSession) -> None:
    org, staff = await _make_org_with_staff(db_session)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=staff.id)

    response = await client.post(
        f"/api/v1/certificates/{certificate.id}/revoke", json={"reason": ""}, headers=auth_headers(staff)
    )
    assert response.status_code == 422


# --- Pagination bounds ------------------------------------------------------


async def test_pagination_rejects_page_size_over_max(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-valpag@example.com")
    response = await client.get(
        "/api/v1/certificates", params={"page": 1, "page_size": 101}, headers=auth_headers(admin)
    )
    assert response.status_code == 422


async def test_pagination_rejects_page_below_one(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-valpag2@example.com")
    response = await client.get("/api/v1/certificates", params={"page": 0}, headers=auth_headers(admin))
    assert response.status_code == 422


async def test_pagination_accepts_max_page_size(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-valpag3@example.com")
    response = await client.get(
        "/api/v1/certificates", params={"page": 1, "page_size": 100}, headers=auth_headers(admin)
    )
    assert response.status_code == 200
