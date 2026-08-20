"""JWT access-token encode/decode.

Access tokens are short-lived and stateless (never persisted); refresh/reset/
verification tokens are opaque random strings whose hash is persisted instead
(see `security/tokens.py`) so a leaked database dump cannot be used to mint
new sessions.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

import jwt
from pydantic import BaseModel

from app.core.config import get_settings
from app.models.enums import UserRole

settings = get_settings()


class TokenType(str, Enum):
    ACCESS = "access"


class TokenPayload(BaseModel):
    sub: str
    role: UserRole
    org_id: str | None
    jti: str
    type: TokenType
    exp: int
    iat: int


def create_access_token(*, user_id: uuid.UUID, role: UserRole, organization_id: uuid.UUID | None) -> str:
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role.value,
        "org_id": str(organization_id) if organization_id else None,
        "jti": str(uuid.uuid4()),
        "type": TokenType.ACCESS.value,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> TokenPayload:
    """Raises jwt.PyJWTError (or subclasses) on any invalid/expired token."""
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    return TokenPayload.model_validate(payload)
