"""Authentication business logic: registration, login (with lockout),
refresh-token rotation (with reuse/theft detection), logout, password reset,
and email verification.

Every public method takes an `ip_address` where relevant so the caller (the
router) never has to reach into request internals itself, and every
security-relevant outcome is written to the audit log.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AccountLockedError, ConflictError, NotFoundError, UnauthorizedError
from app.models.base import utcnow
from app.models.enums import AuditAction, UserRole
from app.models.user import User
from app.repositories.email_verification_token_repository import EmailVerificationTokenRepository
from app.repositories.password_reset_token_repository import PasswordResetTokenRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.security.jwt import create_access_token
from app.security.password import hash_password, verify_password
from app.security.tokens import generate_raw_token, hash_token
from app.services.audit_service import AuditService
from app.tasks.email_tasks import send_email_verification_email, send_password_reset_email

settings = get_settings()


class AuthResult:
    def __init__(self, user: User, access_token: str, refresh_token: str) -> None:
        self.user = user
        self.access_token = access_token
        self.refresh_token = refresh_token


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)
        self.password_reset_tokens = PasswordResetTokenRepository(db)
        self.email_verification_tokens = EmailVerificationTokenRepository(db)
        self.audit = AuditService(db)

    async def register(self, *, email: str, password: str, full_name: str, ip_address: str | None) -> User:
        existing = await self.users.get_by_email(email)
        if existing is not None:
            raise ConflictError("An account with this email already exists.")

        user = await self.users.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole.RECIPIENT,
            is_active=True,
            is_verified=False,
        )
        await self.audit.log(
            action=AuditAction.USER_REGISTERED,
            user_id=user.id,
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )

        raw_token = generate_raw_token()
        await self.email_verification_tokens.create(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=utcnow() + timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS),
        )
        send_email_verification_email.delay(to=user.email, full_name=user.full_name, raw_token=raw_token)

        return user

    async def login(self, *, email: str, password: str, ip_address: str | None) -> AuthResult:
        user = await self.users.get_by_email(email)

        if user is None:
            # Constant-shape failure: don't reveal whether the email exists.
            raise UnauthorizedError("Invalid email or password.")

        if user.is_locked:
            await self.audit.log(
                action=AuditAction.ACCOUNT_LOCKED,
                user_id=user.id,
                entity_type="user",
                entity_id=str(user.id),
                ip_address=ip_address,
            )
            raise AccountLockedError("This account is temporarily locked due to repeated failed logins.")

        if not user.is_active:
            raise UnauthorizedError("This account is inactive.")

        if not verify_password(password, user.hashed_password):
            await self.users.register_failed_login(
                user, max_attempts=settings.MAX_FAILED_LOGIN_ATTEMPTS, lockout_minutes=settings.ACCOUNT_LOCKOUT_MINUTES
            )
            await self.audit.log(
                action=AuditAction.LOGIN_FAILED,
                user_id=user.id,
                entity_type="user",
                entity_id=str(user.id),
                ip_address=ip_address,
            )
            raise UnauthorizedError("Invalid email or password.")

        await self.users.register_successful_login(user)
        await self.audit.log(
            action=AuditAction.LOGIN_SUCCESS,
            user_id=user.id,
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )

        access_token = create_access_token(user_id=user.id, role=user.role, organization_id=user.organization_id)
        raw_refresh_token = await self._issue_refresh_token(user.id)

        return AuthResult(user=user, access_token=access_token, refresh_token=raw_refresh_token)

    async def refresh(self, *, raw_refresh_token: str) -> AuthResult:
        token_hash = hash_token(raw_refresh_token)
        token = await self.refresh_tokens.get_by_hash(token_hash)

        if token is None:
            raise UnauthorizedError("Invalid refresh token.")

        if token.revoked_at is not None:
            # Reuse of an already-rotated token: treat as theft, kill the chain.
            await self.refresh_tokens.revoke_chain_from(token)
            raise UnauthorizedError("This refresh token has already been used. Please log in again.")

        if token.expires_at <= utcnow():
            raise UnauthorizedError("Refresh token has expired.")

        user = await self.users.get_by_id(token.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("User account is inactive or no longer exists.")

        new_raw_refresh_token = await self._issue_refresh_token(user.id)
        new_token_hash = hash_token(new_raw_refresh_token)
        new_token = await self.refresh_tokens.get_by_hash(new_token_hash)
        await self.refresh_tokens.revoke(token, replaced_by_token_id=new_token.id if new_token else None)

        access_token = create_access_token(user_id=user.id, role=user.role, organization_id=user.organization_id)
        return AuthResult(user=user, access_token=access_token, refresh_token=new_raw_refresh_token)

    async def logout(self, *, raw_refresh_token: str, user_id) -> None:
        token = await self.refresh_tokens.get_by_hash(hash_token(raw_refresh_token))
        if token is not None and token.revoked_at is None:
            await self.refresh_tokens.revoke(token)
        await self.audit.log(action=AuditAction.LOGOUT, user_id=user_id, entity_type="user", entity_id=str(user_id))

    async def forgot_password(self, *, email: str) -> None:
        user = await self.users.get_by_email(email)
        if user is None:
            return  # Do not reveal account existence.

        raw_token = generate_raw_token()
        await self.password_reset_tokens.create(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=utcnow() + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
        )
        await self.audit.log(
            action=AuditAction.PASSWORD_RESET_REQUESTED, user_id=user.id, entity_type="user", entity_id=str(user.id)
        )
        send_password_reset_email.delay(to=user.email, full_name=user.full_name, raw_token=raw_token)

    async def reset_password(self, *, raw_token: str, new_password: str) -> None:
        token = await self.password_reset_tokens.get_by_hash(hash_token(raw_token))
        if token is None or not token.is_valid:
            raise UnauthorizedError("This password reset link is invalid or has expired.")

        user = await self.users.get_by_id(token.user_id)
        if user is None:
            raise NotFoundError("User not found.")

        await self.users.set_password(user, hash_password(new_password))
        await self.password_reset_tokens.mark_used(token)
        await self.refresh_tokens.revoke_all_for_user(user.id)
        await self.audit.log(
            action=AuditAction.PASSWORD_RESET_COMPLETED, user_id=user.id, entity_type="user", entity_id=str(user.id)
        )

    async def verify_email(self, *, raw_token: str) -> None:
        token = await self.email_verification_tokens.get_by_hash(hash_token(raw_token))
        if token is None or not token.is_valid:
            raise UnauthorizedError("This verification link is invalid or has expired.")

        user = await self.users.get_by_id(token.user_id)
        if user is None:
            raise NotFoundError("User not found.")

        await self.users.mark_verified(user)
        await self.email_verification_tokens.mark_used(token)
        await self.audit.log(
            action=AuditAction.EMAIL_VERIFIED, user_id=user.id, entity_type="user", entity_id=str(user.id)
        )

    async def _issue_refresh_token(self, user_id) -> str:
        raw_token = generate_raw_token()
        await self.refresh_tokens.create(
            user_id=user_id,
            token_hash=hash_token(raw_token),
            expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        return raw_token
