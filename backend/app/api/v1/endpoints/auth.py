
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.auth import ResendVerificationRequest
from app.repositories.user_repository import UserRepository
from app.services.email_verification_service import EmailVerificationService
from app.core.dependencies import get_current_user
from app.core.security import create_access_token
from app.db.database import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    AuthService,
    RegistrationError,
    EmailNotVerifiedError,
)
from app.services.email_service import (
    EmailService,
    EmailDeliveryError,
)
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.email_verification_service import (
    EmailVerificationService,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Create a student account and send verification email."""

    try:
        user, verification_token = await AuthService.register_user(
            session,
            data,
        )

    except RegistrationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    try:
        await EmailService.send_verification_email(
            recipient_email=user.email,
            token=verification_token,
        )

    except EmailDeliveryError:
        logger.error(
            "Verification email delivery failed for newly registered user."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Your account was created, but the verification email "
                "could not be sent. Please try the verification resend "
                "option later."
            ),
        ) from None

    return UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=data.full_name,
        role=user.role.value,
        is_active=user.is_active,
        is_verified=user.is_verified,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate a verified user and return an access token."""

    try:
        user = await AuthService.authenticate_user(
            session,
            email=data.email,
            password=data.password,
        )

    except EmailNotVerifiedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        user_id=user.id,
        role=user.role.value,
    )

    return TokenResponse(
        access_token=access_token,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Return the currently authenticated user's account information."""

    profile = current_user.profile

    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=profile.full_name if profile else "",
        role=current_user.role.value,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
    )



@router.post(
    "/resend-verification",
    status_code=status.HTTP_200_OK,
)
async def resend_verification(
    data: ResendVerificationRequest,
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:

    generic_message = (
        "If an eligible account exists, a verification email "
        "will be sent shortly."
    )

    user = await UserRepository.get_by_email(
        session,
        data.email.lower(),
    )

    if user is None or user.is_verified or not user.is_active:
        return {"message": generic_message}

    try:
        verification_token = (
            await EmailVerificationService.create_verification_token(
                session,
                user_id=user.id,
            )
        )

        await session.commit()

    except Exception:
        await session.rollback()
        logger.exception("Failed to create verification token.")
        return {"message": generic_message}

    try:
        await EmailService.send_verification_email(
            recipient_email=user.email,
            token=verification_token,
        )

    except EmailDeliveryError:
        logger.error("Verification resend email delivery failed.")

    return {"message": generic_message}



@router.post(
    "/verify-email",
    status_code=status.HTTP_200_OK,
)
async def verify_email(
    data: VerifyEmailRequest,
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Verify a user's email address using a single-use token.
    """

    try:
        is_verified = (
            await EmailVerificationService.verify_email_token(
                session,
                token=data.token,
            )
        )

        if not is_verified:
            await session.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification link.",
            )

        await session.commit()

        return {
            "message": "Email address verified successfully. You can now log in."
        }

    except HTTPException:
        raise

    except Exception:
        await session.rollback()
        logger.exception("Email verification failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email verification could not be completed.",
        ) from None
