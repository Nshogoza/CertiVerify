import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.common import DataResponse
from app.schemas.verification import VerificationResponse
from app.security.rate_limit import limiter
from app.services.verification_service import VerificationService

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/verify/{certificate_id}", response_model=DataResponse[VerificationResponse])
@limiter.limit("30/minute")
async def verify_certificate(
    request: Request,
    certificate_id: uuid.UUID,
    token: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
) -> DataResponse:
    service = VerificationService(db)
    result = await service.verify(
        certificate_id=certificate_id,
        token=token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return DataResponse(data=result)
