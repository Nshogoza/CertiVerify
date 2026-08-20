from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.enums import CertificateStatus, UserRole
from app.models.user import User
from app.schemas.certificate import CertificateCreate, CertificateResponse, CertificateRevoke, CertificateUpdate
from app.schemas.common import DataResponse, PaginatedResponse, PaginationParams, pagination_params
from app.security.dependencies import get_current_user, require_role, require_same_organization
from app.services.certificate_service import CertificateService
from app.tasks.certificate_tasks import generate_certificate_assets

router = APIRouter(prefix="/certificates", tags=["certificates"])
settings = get_settings()


@router.post("/organizations/{organization_id}", response_model=DataResponse[CertificateResponse], status_code=201)
async def create_certificate(
    organization_id: uuid.UUID,
    payload: CertificateCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZATION)),
) -> DataResponse:
    require_same_organization(organization_id, current_user)
    service = CertificateService(db)
    certificate = await service.create(
        organization_id=organization_id,
        recipient_name=payload.recipient_name,
        recipient_email=payload.recipient_email,
        title=payload.title,
        description=payload.description,
        issue_date=payload.issue_date,
        expiry_date=payload.expiry_date,
        created_by=current_user,
    )
    background_tasks.add_task(generate_certificate_assets.delay, certificate_id=str(certificate.id))
    return DataResponse(data=CertificateResponse.model_validate(certificate))


@router.get("", response_model=PaginatedResponse[CertificateResponse])
async def list_certificates(
    params: PaginationParams = Depends(pagination_params),
    status: CertificateStatus | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse:
    service = CertificateService(db)
    items, total = await service.list_for_viewer(params, current_user, status=status)
    return PaginatedResponse.build(
        [CertificateResponse.model_validate(item) for item in items],
        page=params.page,
        page_size=params.page_size,
        total_items=total,
    )


@router.get("/{certificate_id}", response_model=DataResponse[CertificateResponse])
async def get_certificate(
    certificate_id: uuid.UUID, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
) -> DataResponse:
    service = CertificateService(db)
    certificate = await service.get_for_viewer(certificate_id, current_user)
    return DataResponse(data=CertificateResponse.model_validate(certificate))


@router.patch("/{certificate_id}", response_model=DataResponse[CertificateResponse])
async def update_certificate(
    certificate_id: uuid.UUID,
    payload: CertificateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZATION)),
) -> DataResponse:
    service = CertificateService(db)
    certificate = await service.update(
        certificate_id,
        title=payload.title,
        description=payload.description,
        expiry_date=payload.expiry_date,
        updated_by=current_user,
    )
    return DataResponse(data=CertificateResponse.model_validate(certificate))


@router.post("/{certificate_id}/revoke", response_model=DataResponse[CertificateResponse])
async def revoke_certificate(
    certificate_id: uuid.UUID,
    payload: CertificateRevoke,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.ORGANIZATION)),
) -> DataResponse:
    service = CertificateService(db)
    certificate = await service.revoke(certificate_id, reason=payload.reason, revoked_by=current_user)
    return DataResponse(data=CertificateResponse.model_validate(certificate))


@router.get("/{certificate_id}/download")
async def download_certificate_pdf(
    certificate_id: uuid.UUID, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
) -> FileResponse:
    service = CertificateService(db)
    certificate = await service.get_for_viewer(certificate_id, current_user)

    if not certificate.pdf_path:
        raise NotFoundError("The certificate PDF is still being generated. Please try again shortly.")

    # `pdf_path` is a relative path we generated ourselves (see certificate_tasks.py) —
    # resolved against STORAGE_DIR, never taken from user input.
    absolute_path = (Path(settings.STORAGE_DIR) / certificate.pdf_path).resolve()
    storage_root = Path(settings.STORAGE_DIR).resolve()
    if storage_root not in absolute_path.parents or not absolute_path.is_file():
        raise NotFoundError("Certificate PDF not found.")

    return FileResponse(absolute_path, media_type="application/pdf", filename=f"certificate-{certificate.id}.pdf")
