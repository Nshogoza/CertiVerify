"""Shared pytest fixtures.

Tests run against a real Postgres database (`<POSTGRES_DB>_test`, created
automatically if missing) rather than SQLite — native enums, JSONB, and
`ON DELETE` behavior all differ enough from SQLite that testing against
anything else would mean not really testing the schema.

Each test gets its own outer transaction that is rolled back at teardown; the
app's `get_db` override joins that transaction via a SAVEPOINT
(`join_transaction_mode="create_savepoint"`), so the app's own commit-per-
request logic still runs for real during the test, but nothing persists past
it.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

import psycopg2
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Base

settings = get_settings()

_TEST_DB_NAME = "certiverify_test"


def _admin_dsn_parts() -> dict:
    # SYNC_DATABASE_URL looks like postgresql+psycopg2://user:pass@host:port/dbname
    without_scheme = settings.SYNC_DATABASE_URL.split("://", 1)[1]
    creds, hostdb = without_scheme.split("@", 1)
    user, password = creds.split(":", 1)
    hostport, _dbname = hostdb.split("/", 1)
    host, port = hostport.split(":", 1)
    return {"user": user, "password": password, "host": host, "port": int(port)}


def _recreate_test_database() -> None:
    """Drops and recreates the whole test database rather than relying on
    `Base.metadata.drop_all`/`create_all` against whatever state a previous
    (possibly interrupted) test run left behind — a fresh database is the
    only state that's guaranteed consistent with the current models."""
    parts = _admin_dsn_parts()
    conn = psycopg2.connect(dbname="postgres", **parts)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (_TEST_DB_NAME,),
            )
            cur.execute(f'DROP DATABASE IF EXISTS "{_TEST_DB_NAME}"')
            cur.execute(f'CREATE DATABASE "{_TEST_DB_NAME}"')
    finally:
        conn.close()


def _test_database_url() -> str:
    base, _, _dbname = settings.DATABASE_URL.rpartition("/")
    return f"{base}/{_TEST_DB_NAME}"


def _test_sync_database_url() -> str:
    base, _, _dbname = settings.SYNC_DATABASE_URL.rpartition("/")
    return f"{base}/{_TEST_DB_NAME}"


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
def _prepare_schema() -> None:
    """Schema setup is deliberately synchronous (psycopg2, not asyncpg) so it
    never touches an asyncio event loop — the async engine used by each test
    is created fresh, per test, in that test's own event loop (see
    `db_session` below); sharing one async engine across function-scoped test
    loops is what causes asyncpg's "attached to a different loop" errors."""
    _recreate_test_database()
    sync_engine = create_engine(_test_sync_database_url())
    Base.metadata.create_all(bind=sync_engine)
    sync_engine.dispose()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(_test_database_url())
    connection = await engine.connect()
    outer_transaction = await connection.begin()
    session = AsyncSession(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)

    yield session

    await session.close()
    await outer_transaction.rollback()
    await connection.close()
    await engine.dispose()


@pytest.fixture(autouse=True)
def _stub_celery_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests exercise business logic and DB state, not the Celery/Redis
    pipeline (that's covered by the live docker-compose smoke test) — stubbing
    `.delay()` keeps the suite hermetic and runnable without Redis up."""
    from app.tasks.certificate_tasks import generate_certificate_assets
    from app.tasks.email_tasks import (
        send_certificate_issued_email,
        send_email_verification_email,
        send_password_reset_email,
    )

    for task in (
        generate_certificate_assets,
        send_certificate_issued_email,
        send_email_verification_email,
        send_password_reset_email,
    ):
        monkeypatch.setattr(task, "delay", lambda *args, **kwargs: None)


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    from app.core.exceptions import AppError
    from app.main import app
    from app.security.rate_limit import limiter

    async def override_get_db():
        # Mirrors app.core.database.get_db's commit/rollback rules exactly
        # (see the comment there) — an AppError still commits its side effects.
        try:
            yield db_session
        except AppError:
            await db_session.commit()
            raise
        except Exception:
            await db_session.rollback()
            raise
        else:
            await db_session.commit()

    app.dependency_overrides[get_db] = override_get_db
    limiter.enabled = False

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    limiter.enabled = True
