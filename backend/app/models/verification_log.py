from __future__ import annotations

import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import VerificationResult


class VerificationLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One row per verification attempt (public, unauthenticated) — the basis
    for verification-activity analytics and abuse/anomaly detection."""

    __tablename__ = "verification_logs"

    certificate_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("certificates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    requested_certificate_id: Mapped[str] = mapped_column(String(255), nullable=False)

    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    country: Mapped[str | None] = mapped_column(String(2), nullable=True)

    result: Mapped[VerificationResult] = mapped_column(
        SAEnum(VerificationResult, name="verification_result", native_enum=True),
        nullable=False,
        index=True,
    )
