from __future__ import annotations

import secrets
import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import CertificateStatus

if TYPE_CHECKING:
    from app.models.certificate_revocation import CertificateRevocation
    from app.models.organization import Organization


def generate_verification_token() -> str:
    """32+ bytes of randomness, URL-safe. Kept separate from the certificate's
    UUID so verification requires *both* the id and this token — the UUID alone
    (visible in the QR/URL) is not sufficient to prove authenticity server-side,
    but forging a matching token without server access is infeasible."""
    return secrets.token_urlsafe(32)


class Certificate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "certificates"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    recipient_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    recipient_name: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient_email: Mapped[str] = mapped_column(String(320), nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    status: Mapped[CertificateStatus] = mapped_column(
        SAEnum(CertificateStatus, name="certificate_status", native_enum=True),
        nullable=False,
        default=CertificateStatus.ACTIVE,
        index=True,
    )

    verification_token: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, default=generate_verification_token, index=True
    )

    qr_code_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_by: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )

    organization: Mapped[Organization] = relationship("Organization", back_populates="certificates")
    revocations: Mapped[list[CertificateRevocation]] = relationship(
        "CertificateRevocation", back_populates="certificate", order_by="CertificateRevocation.revoked_at.desc()"
    )
