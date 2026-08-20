from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.schemas.common import DataResponse
from app.schemas.user import UserResponse
from app.security.dependencies import get_current_user
from app.security.rate_limit import limiter
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth")


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/register", response_model=DataResponse[UserResponse], status_code=201)
@limiter.limit("3/minute")
async def register(request: Request, payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> DataResponse:
    service = AuthService(db)
    user = await service.register(
        email=payload.email, password=payload.password, full_name=payload.full_name, ip_address=_client_ip(request)
    )
    return DataResponse(data=UserResponse.model_validate(user))


@router.post("/login", response_model=DataResponse[TokenResponse])
@limiter.limit("5/minute")
async def login(request: Request, payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> DataResponse:
    service = AuthService(db)
    result = await service.login(email=payload.email, password=payload.password, ip_address=_client_ip(request))
    return DataResponse(
        data=TokenResponse(
            access_token=result.access_token,
            refresh_token=result.refresh_token,
            user=UserResponse.model_validate(result.user),
        )
    )


@router.post("/refresh", response_model=DataResponse[TokenResponse])
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> DataResponse:
    service = AuthService(db)
    result = await service.refresh(raw_refresh_token=payload.refresh_token)
    return DataResponse(
        data=TokenResponse(
            access_token=result.access_token,
            refresh_token=result.refresh_token,
            user=UserResponse.model_validate(result.user),
        )
    )


@router.post("/logout", response_model=DataResponse[dict])
async def logout(
    payload: LogoutRequest, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)
) -> DataResponse:
    service = AuthService(db)
    await service.logout(raw_refresh_token=payload.refresh_token, user_id=current_user.id)
    return DataResponse(data={"message": "Logged out successfully."})


@router.post("/forgot-password", response_model=DataResponse[dict])
@limiter.limit("3/minute")
async def forgot_password(
    request: Request, payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)
) -> DataResponse:
    service = AuthService(db)
    await service.forgot_password(email=payload.email)
    return DataResponse(data={"message": "If an account with this email exists, a reset link has been sent."})


@router.post("/reset-password", response_model=DataResponse[dict])
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)) -> DataResponse:
    service = AuthService(db)
    await service.reset_password(raw_token=payload.token, new_password=payload.new_password)
    return DataResponse(data={"message": "Password has been reset successfully."})


@router.post("/verify-email", response_model=DataResponse[dict])
async def verify_email(payload: VerifyEmailRequest, db: AsyncSession = Depends(get_db)) -> DataResponse:
    service = AuthService(db)
    await service.verify_email(raw_token=payload.token)
    return DataResponse(data={"message": "Email verified successfully."})


@router.get("/me", response_model=DataResponse[UserResponse])
async def me(current_user=Depends(get_current_user)) -> DataResponse:
    return DataResponse(data=UserResponse.model_validate(current_user))
