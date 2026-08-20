from __future__ import annotations

from app.models.user import User
from app.security.jwt import create_access_token


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(user_id=user.id, role=user.role, organization_id=user.organization_id)
    return {"Authorization": f"Bearer {token}"}
