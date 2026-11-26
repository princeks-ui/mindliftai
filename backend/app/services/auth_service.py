
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.consent import CONSENT_POLICY_VERSION
from app.core.security import hash_password, verify_password
from app.repositories.consent_repository import ConsentRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest
from app.schemas.consent import ConsentType
from app.services.email_verification_service import EmailVerificationService


class RegistrationError(Exception):
    """Raised when account registration cannot be completed."""


class EmailNotVerifiedError(Exception):
    """Raised when an unverified user attempts to log in."""


class AuthService:
    """Business logic for authentication-related operations."""

    @staticmethod
    async def register_user(
        session: AsyncSession,
        data: RegisterRequest,
    ):
        normalized_email = data.email.lower()

        if not data.consent_accepted:
            raise RegistrationError(
                "Consent is required to create an account."
            )

        existing_user = await UserRepository.get_by_email(
            session,
            normalized_email,
        )

        if existing_user is not None:
            raise RegistrationError(
                "An account with this email already exists."
            )

        password_hash = hash_password(data.password)

        try:
            user = await UserRepository.create(
                session,
                email=normalized_email,
                password_hash=password_hash,
            )

            await ProfileRepository.create(
                session,
                user_id=user.id,
                full_name=data.full_name,
            )

            now = datetime.now(UTC)

            await ConsentRepository.create(
                session,
                user_id=user.id,
                consent_type=ConsentType.WELLNESS_ASSESSMENT,
                is_granted=True,
                policy_version=CONSENT_POLICY_VERSION,
                granted_at=now,
                revoked_at=None,
            )

            verification_token = (
                await EmailVerificationService.create_verification_token(
                    session,
                    user_id=user.id,
                )
            )

            await session.commit()
            await session.refresh(user)

            return user, verification_token

        except IntegrityError:
            await session.rollback()
            raise RegistrationError(
                "An account with this email already exists."
            ) from None

        except Exception:
            await session.rollback()
            raise

    @staticmethod
    async def authenticate_user(
        session: AsyncSession,
        *,
        email: str,
        password: str,
    ):
        normalized_email = email.lower()

        user = await UserRepository.get_by_email(
            session,
            normalized_email,
        )

        if user is None:
            return None

        if not user.is_active:
            return None

        if not verify_password(password, user.password_hash):
            return None

        if not user.is_verified:
            raise EmailNotVerifiedError(
                "Email not verified. Please verify your email before logging in."
            )

        return user
