"""Celery task that generates a certificate's QR code and PDF after creation.

Runs against the *sync* engine (see `app.core.database.get_sync_db`) since
Celery's prefork worker model doesn't mix with asyncio sessions. The relative
paths (not absolute filesystem paths) are persisted on the model — absolute
paths depend on where the container mounts `STORAGE_DIR`, which shouldn't
leak into stored data.
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.database import get_sync_db
from app.models.certificate import Certificate
from app.models.organization import Organization
from app.tasks.celery_app import celery_app
from app.tasks.email_tasks import send_certificate_issued_email
from app.utils.pdf_util import generate_certificate_pdf
from app.utils.qrcode_util import generate_qr_code

logger = logging.getLogger(__name__)
settings = get_settings()


@celery_app.task(name="generate_certificate_assets", bind=True, max_retries=3, default_retry_delay=15)
def generate_certificate_assets(self, *, certificate_id: str) -> None:
    with get_sync_db() as db:
        certificate = db.get(Certificate, uuid.UUID(certificate_id))
        if certificate is None:
            logger.error("Certificate %s not found; skipping asset generation.", certificate_id)
            return

        organization = db.get(Organization, certificate.organization_id)

        try:
            qr_path = generate_qr_code(
                certificate_id=str(certificate.id), verification_token=certificate.verification_token
            )
            pdf_path = generate_certificate_pdf(
                certificate_id=str(certificate.id),
                organization_name=organization.name if organization else "Unknown Organization",
                recipient_name=certificate.recipient_name,
                certificate_title=certificate.title,
                description=certificate.description,
                issue_date=certificate.issue_date,
                expiry_date=certificate.expiry_date,
                status=certificate.status.value,
                qr_code_path=qr_path,
            )
        except Exception as exc:  # noqa: BLE001 — retry on any rendering failure
            raise self.retry(exc=exc) from exc

        storage_root = Path(settings.STORAGE_DIR)
        certificate.qr_code_path = str(qr_path.relative_to(storage_root))
        certificate.pdf_path = str(pdf_path.relative_to(storage_root))
        db.commit()

        send_certificate_issued_email.delay(
            to=certificate.recipient_email,
            recipient_name=certificate.recipient_name,
            certificate_title=certificate.title,
            certificate_id=str(certificate.id),
        )
