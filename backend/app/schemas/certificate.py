from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models.enums import CertificateStatus


class CertificateCreate(BaseModel):
    recipient_name: str = Field(min_length=1, max_length=255)
    recipient_email: EmailStr
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    issue_date: date
    expiry_date: date | None = None

    @model_validator(mode="after")
    def _expiry_after_issue(self) -> CertificateCreate:
        if self.expiry_date is not None and self.expiry_date < self.issue_date:
            raise ValueError("expiry_date cannot be before issue_date")
        return self


class CertificateUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    expiry_date: date | None = None


class CertificateRevoke(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class CertificateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    recipient_name: str
    recipient_email: EmailStr
    title: str
    description: str | None
    issue_date: date
    expiry_date: date | None
    status: CertificateStatus
    qr_code_path: str | None
    pdf_path: str | None
    created_at: datetime
