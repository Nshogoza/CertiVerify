from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import utcnow
from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, *, user_id: uuid.UUID, token_hash: str, expires_at: datetime) -> RefreshToken:
        token = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def revoke(self, token: RefreshToken, *, replaced_by_token_id: uuid.UUID | None = None) -> None:
        token.revoked_at = utcnow()
        token.replaced_by_token_id = replaced_by_token_id
        await self.db.flush()

    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        stmt = select(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        tokens = (await self.db.execute(stmt)).scalars().all()
        for token in tokens:
            token.revoked_at = utcnow()
        await self.db.flush()

    async def revoke_chain_from(self, token: RefreshToken) -> None:
        """Walk forward through the rotation chain, revoking every descendant.
        Used when a revoked (already-rotated) token is presented again — a
        strong signal of token theft, so the whole chain is invalidated."""
        current: RefreshToken | None = token
        seen: set[uuid.UUID] = set()
        while current is not None and current.id not in seen:
            seen.add(current.id)
            if current.revoked_at is None:
                current.revoked_at = utcnow()
            if current.replaced_by_token_id is None:
                break
            current = await self.db.get(RefreshToken, current.replaced_by_token_id)
        await self.db.flush()
