"""FastAPI dependencies for authentication and role-based access control.

`get_current_user` is the only dependency that talks to the database; every
other dependency here composes on top of it, so route handlers declare intent
directly (`Depends(require_role(UserRole.ADMIN))`) rather than re-checking
`current_user.role` inline.
"""

from __future__ import annotations

import uuid

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.models.enums import UserRole
from app.models.user import User
from app.security.jwt import decode_access_token

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedError("Missing authentication credentials.")

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Access token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid access token.") from exc

    user = (await db.execute(select(User).where(User.id == uuid.UUID(payload.sub)))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is inactive or no longer exists.")

    return user


def require_role(*allowed_roles: UserRole):
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError("You do not have permission to perform this action.")
        return current_user

    return dependency


def require_same_organization(organization_id: uuid.UUID, current_user: User) -> None:
    """Defense-in-depth check for ORGANIZATION-role users: never trust the
    router-level role check alone — every repository query for org-scoped
    resources also filters by `organization_id` directly."""
    if current_user.role == UserRole.ADMIN:
        return
    if current_user.organization_id != organization_id:
        raise ForbiddenError("You do not have access to this organization's resources.")
