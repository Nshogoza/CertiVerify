"""SQLAlchemy engine/session setup.

Two engines are maintained deliberately:
- `async_engine` / `AsyncSessionLocal` — used by the FastAPI request path.
- `sync_engine` / `SyncSessionLocal` — used by Celery tasks and Alembic, since
  Celery's worker model does not mix cleanly with asyncio event loops.

Both point at the same database; only the driver differs (asyncpg vs psycopg2).
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Generator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.exceptions import AppError

settings = get_settings()

async_engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True, echo=settings.DEBUG)
AsyncSessionLocal = async_sessionmaker(bind=async_engine, expire_on_commit=False, autoflush=False)

sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_pre_ping=True, echo=False)
SyncSessionLocal = sessionmaker(bind=sync_engine, expire_on_commit=False, autoflush=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped async session.

    Commits once at the end of a successful request; services/repositories
    only ever `flush()`, never `commit()`, so the request is the transaction
    boundary. An `AppError` (wrong password, token reuse, etc.) is an
    *expected*, structured outcome — not a crash — and often has an
    intentional side effect that must survive it (e.g. incrementing the
    failed-login counter, or revoking a stolen refresh-token chain), so it
    still commits. Any other exception is a genuine failure and rolls back."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except AppError:
            await session.commit()
            raise
        except Exception:
            await session.rollback()
            raise
        else:
            await session.commit()


@contextmanager
def get_sync_db() -> Generator[Session, None, None]:
    """Context manager yielding a sync session, for Celery tasks."""
    session = SyncSessionLocal()
    try:
        yield session
    finally:
        session.close()
