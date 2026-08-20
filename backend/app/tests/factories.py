"""Test data factories — thin wrappers over the repositories, bypassing the
HTTP layer so test setup isn't re-testing registration/login on every test."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.certificate import Certificate
from app.models.enums import UserRole
from app.models.organization import Organization
from app.models.user import User
from app.security.password import hash_password

DEFAULT_PASSWORD = "TestPassw0rd!"


async def make_user(
    db: AsyncSession,
    *,
    email: str | None = None,
    role: UserRole = UserRole.RECIPIENT,
    organization_id: uuid.UUID | None = None,
    password: str = DEFAULT_PASSWORD,
    is_active: bool = True,
    is_verified: bool = True,
) -> User:
    user = User(
        email=(email or f"{uuid.uuid4().hex[:12]}@example.com").lower(),
        hashed_password=hash_password(password),
        full_name="Test User",
        role=role,
        organization_id=organization_id,
        is_active=is_active,
        is_verified=is_verified,
    )
    db.add(user)
    await db.flush()
    return user


async def make_organization(db: AsyncSession, *, created_by: uuid.UUID, name: str | None = None) -> Organization:
    suffix = uuid.uuid4().hex[:8]
    org = Organization(name=name or f"Test Org {suffix}", slug=f"test-org-{suffix}", created_by=created_by)
    db.add(org)
    await db.flush()
    return org


async def make_certificate(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    created_by: uuid.UUID,
    recipient_name: str = "Jane Recipient",
    recipient_email: str = "recipient@example.com",
    title: str = "Certificate of Completion",
    expiry_date: date | None = None,
) -> Certificate:
    certificate = Certificate(
        organization_id=organization_id,
        recipient_name=recipient_name,
        recipient_email=recipient_email.lower(),
        title=title,
        issue_date=date.today() - timedelta(days=1),
        expiry_date=expiry_date,
        created_by=created_by,
    )
    db.add(certificate)
    await db.flush()
    return certificate
