from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """Liveness probe — no dependencies, always returns 200 if the process is up."""
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> dict:
    """Readiness probe — confirms the database connection is actually usable."""
    await db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
