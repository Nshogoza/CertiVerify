import uuid
from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.tests.factories import make_certificate, make_organization, make_user


async def test_verify_valid_certificate(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-verify@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=admin.id)

    response = await client.get(
        f"/api/v1/public/verify/{certificate.id}", params={"token": certificate.verification_token}
    )
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["result"] == "VALID"
    assert body["recipient_name"] == certificate.recipient_name


async def test_verify_wrong_token_is_invalid(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-verify2@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=admin.id)

    response = await client.get(f"/api/v1/public/verify/{certificate.id}", params={"token": "wrong-token"})
    assert response.status_code == 200
    assert response.json()["data"]["result"] == "INVALID"


async def test_verify_unknown_certificate_id_is_invalid(client: AsyncClient) -> None:
    response = await client.get(f"/api/v1/public/verify/{uuid.uuid4()}", params={"token": "anything"})
    assert response.status_code == 200
    assert response.json()["data"]["result"] == "INVALID"


async def test_verify_expired_certificate(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-verify3@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    certificate = await make_certificate(
        db_session, organization_id=org.id, created_by=admin.id, expiry_date=date.today() - timedelta(days=1)
    )

    response = await client.get(
        f"/api/v1/public/verify/{certificate.id}", params={"token": certificate.verification_token}
    )
    assert response.json()["data"]["result"] == "EXPIRED"


async def test_verify_revoked_certificate_includes_reason(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-verify4@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=admin.id)

    from app.tests.utils import auth_headers

    await client.post(
        f"/api/v1/certificates/{certificate.id}/revoke",
        json={"reason": "Issued in error"},
        headers=auth_headers(admin),
    )

    response = await client.get(
        f"/api/v1/public/verify/{certificate.id}", params={"token": certificate.verification_token}
    )
    body = response.json()["data"]
    assert body["result"] == "REVOKED"
    assert body["revocation_reason"] == "Issued in error"


async def test_verification_is_logged(client: AsyncClient, db_session: AsyncSession) -> None:
    from sqlalchemy import select

    from app.models.verification_log import VerificationLog

    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-verify5@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    certificate = await make_certificate(db_session, organization_id=org.id, created_by=admin.id)

    await client.get(f"/api/v1/public/verify/{certificate.id}", params={"token": certificate.verification_token})

    logs = (
        (await db_session.execute(select(VerificationLog).where(VerificationLog.certificate_id == certificate.id)))
        .scalars()
        .all()
    )
    assert len(logs) == 1
    assert logs[0].result.value == "VALID"
