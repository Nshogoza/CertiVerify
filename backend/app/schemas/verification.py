from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel

from app.models.enums import VerificationResult


class VerificationResponse(BaseModel):
    result: VerificationResult
    certificate_id: uuid.UUID | None = None
    certificate_title: str | None = None
    recipient_name: str | None = None
    organization_name: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    revocation_reason: str | None = None
