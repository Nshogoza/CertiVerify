from __future__ import annotations

from app.core.config import get_settings
from app.tasks.celery_app import celery_app
from app.utils.email import send_email

settings = get_settings()


@celery_app.task(name="send_password_reset_email", bind=True, max_retries=3, default_retry_delay=30)
def send_password_reset_email(self, *, to: str, full_name: str, raw_token: str) -> None:
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
    try:
        send_email(
            to=to,
            subject="Reset your CertiVerify password",
            html_body=(
                f"<p>Hi {full_name},</p>"
                f"<p>Click the link below to reset your password. This link expires in "
                f"{settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES} minutes.</p>"
                f'<p><a href="{reset_url}">{reset_url}</a></p>'
                f"<p>If you did not request this, you can safely ignore this email.</p>"
            ),
        )
    except OSError as exc:
        raise self.retry(exc=exc) from exc


@celery_app.task(name="send_email_verification_email", bind=True, max_retries=3, default_retry_delay=30)
def send_email_verification_email(self, *, to: str, full_name: str, raw_token: str) -> None:
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_token}"
    try:
        send_email(
            to=to,
            subject="Verify your CertiVerify account",
            html_body=(
                f"<p>Hi {full_name},</p>"
                f"<p>Welcome to CertiVerify. Please verify your email address:</p>"
                f'<p><a href="{verify_url}">{verify_url}</a></p>'
            ),
        )
    except OSError as exc:
        raise self.retry(exc=exc) from exc


@celery_app.task(name="send_certificate_issued_email", bind=True, max_retries=3, default_retry_delay=30)
def send_certificate_issued_email(
    self, *, to: str, recipient_name: str, certificate_title: str, certificate_id: str
) -> None:
    verify_url = f"{settings.FRONTEND_URL}/verify/{certificate_id}"
    try:
        send_email(
            to=to,
            subject=f"Your certificate: {certificate_title}",
            html_body=(
                f"<p>Hi {recipient_name},</p>"
                f'<p>Your certificate "{certificate_title}" has been issued. '
                f"You can view and verify it here:</p>"
                f'<p><a href="{verify_url}">{verify_url}</a></p>'
            ),
        )
    except OSError as exc:
        raise self.retry(exc=exc) from exc
