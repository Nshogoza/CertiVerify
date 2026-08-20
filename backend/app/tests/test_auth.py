from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.tests.factories import DEFAULT_PASSWORD, make_user

settings = get_settings()


async def test_register_creates_unverified_recipient(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "newuser@example.com", "password": "Sup3rSecret!", "full_name": "New User"},
    )
    assert response.status_code == 201
    body = response.json()["data"]
    assert body["role"] == "RECIPIENT"
    assert body["is_verified"] is False


async def test_register_rejects_duplicate_email(client: AsyncClient, db_session: AsyncSession) -> None:
    await make_user(db_session, email="dupe@example.com")

    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "dupe@example.com", "password": "Sup3rSecret!", "full_name": "Dupe"},
    )
    assert response.status_code == 409


async def test_login_success_returns_tokens(client: AsyncClient, db_session: AsyncSession) -> None:
    await make_user(db_session, email="login@example.com")

    response = await client.post(
        "/api/v1/auth/login", json={"email": "login@example.com", "password": DEFAULT_PASSWORD}
    )
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["access_token"]
    assert body["refresh_token"]


async def test_login_wrong_password_fails(client: AsyncClient, db_session: AsyncSession) -> None:
    await make_user(db_session, email="wrongpass@example.com")

    response = await client.post(
        "/api/v1/auth/login", json={"email": "wrongpass@example.com", "password": "not-the-password"}
    )
    assert response.status_code == 401


async def test_account_locks_after_max_failed_attempts(client: AsyncClient, db_session: AsyncSession) -> None:
    await make_user(db_session, email="lockout@example.com")

    for _ in range(settings.MAX_FAILED_LOGIN_ATTEMPTS):
        await client.post("/api/v1/auth/login", json={"email": "lockout@example.com", "password": "wrong"})

    response = await client.post(
        "/api/v1/auth/login", json={"email": "lockout@example.com", "password": DEFAULT_PASSWORD}
    )
    assert response.status_code == 423


async def test_refresh_rotates_token_and_old_one_becomes_unusable(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await make_user(db_session, email="rotate@example.com")
    login_response = await client.post(
        "/api/v1/auth/login", json={"email": "rotate@example.com", "password": DEFAULT_PASSWORD}
    )
    old_refresh_token = login_response.json()["data"]["refresh_token"]

    refresh_response = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh_token})
    assert refresh_response.status_code == 200
    new_refresh_token = refresh_response.json()["data"]["refresh_token"]
    assert new_refresh_token != old_refresh_token

    reuse_response = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh_token})
    assert reuse_response.status_code == 401

    # Reuse-detection revokes the whole chain, so even the *new* token is now dead.
    chain_response = await client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh_token})
    assert chain_response.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient, db_session: AsyncSession) -> None:
    await make_user(db_session, email="logout@example.com")
    login_response = await client.post(
        "/api/v1/auth/login", json={"email": "logout@example.com", "password": DEFAULT_PASSWORD}
    )
    tokens = login_response.json()["data"]
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    logout_response = await client.post(
        "/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}, headers=headers
    )
    assert logout_response.status_code == 200

    refresh_response = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_response.status_code == 401


async def test_me_requires_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


async def test_me_returns_current_user(client: AsyncClient, db_session: AsyncSession) -> None:
    from app.tests.utils import auth_headers

    user = await make_user(db_session, email="me@example.com")

    response = await client.get("/api/v1/auth/me", headers=auth_headers(user))
    assert response.status_code == 200
    assert response.json()["data"]["email"] == "me@example.com"
