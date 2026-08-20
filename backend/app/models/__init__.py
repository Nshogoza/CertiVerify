"""Import every model here so `Base.metadata` is fully populated for Alembic
autogenerate and for `Base.metadata.create_all()` in tests."""

from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.certificate import Certificate
from app.models.certificate_revocation import CertificateRevocation
from app.models.email_verification_token import EmailVerificationToken
from app.models.organization import Organization
from app.models.password_reset_token import PasswordResetToken
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.models.verification_log import VerificationLog

__all__ = [
    "Base",
    "AuditLog",
    "Certificate",
    "CertificateRevocation",
    "EmailVerificationToken",
    "Organization",
    "PasswordResetToken",
    "RefreshToken",
    "User",
    "VerificationLog",
]
