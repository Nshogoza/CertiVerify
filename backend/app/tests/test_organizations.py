from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.tests.factories import make_organization, make_user
from app.tests.utils import auth_headers


async def test_admin_can_create_organization(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-org@example.com")

    response = await client.post(
        "/api/v1/organizations",
        json={"name": "Acme University", "slug": "acme-university"},
        headers=auth_headers(admin),
    )
    assert response.status_code == 201
    assert response.json()["data"]["slug"] == "acme-university"


async def test_non_admin_cannot_create_organization(client: AsyncClient, db_session: AsyncSession) -> None:
    recipient = await make_user(db_session, role=UserRole.RECIPIENT, email="recip-org@example.com")

    response = await client.post(
        "/api/v1/organizations", json={"name": "Acme", "slug": "acme"}, headers=auth_headers(recipient)
    )
    assert response.status_code == 403


async def test_duplicate_slug_conflicts(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-org2@example.com")
    await make_organization(db_session, created_by=admin.id, name="Existing")

    org = await make_organization(db_session, created_by=admin.id)

    response = await client.post(
        "/api/v1/organizations", json={"name": "Another", "slug": org.slug}, headers=auth_headers(admin)
    )
    assert response.status_code == 409


async def test_org_staff_can_invite_staff_to_own_org(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-org3@example.com")
    org = await make_organization(db_session, created_by=admin.id)
    staff = await make_user(
        db_session, role=UserRole.ORGANIZATION, organization_id=org.id, email="staff-org3@example.com"
    )

    response = await client.post(
        f"/api/v1/organizations/{org.id}/staff",
        json={"email": "newstaff@example.com", "password": "Sup3rSecret!", "full_name": "New Staff"},
        headers=auth_headers(staff),
    )
    assert response.status_code == 201
    assert response.json()["data"]["role"] == "ORGANIZATION"


async def test_org_staff_cannot_invite_staff_to_other_org(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await make_user(db_session, role=UserRole.ADMIN, email="admin-org4@example.com")
    org_a = await make_organization(db_session, created_by=admin.id)
    org_b = await make_organization(db_session, created_by=admin.id)
    staff_a = await make_user(
        db_session, role=UserRole.ORGANIZATION, organization_id=org_a.id, email="staffa4@example.com"
    )

    response = await client.post(
        f"/api/v1/organizations/{org_b.id}/staff",
        json={"email": "sneaky@example.com", "password": "Sup3rSecret!", "full_name": "Sneaky"},
        headers=auth_headers(staff_a),
    )
    assert response.status_code == 403
