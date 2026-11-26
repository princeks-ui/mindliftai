
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.email_verification_token import EmailVerificationToken
from app.models.user import User


class EmailVerificationService:
    """Secure email verification token management."""

    @staticmethod
    def _hash_token(token: str) -> str:
        """Return SHA-256 hash of the raw verification token."""
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    async def create_verification_token(
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> str:
        """
        Generate a secure verification token.

        Only its SHA-256 hash is stored in the database.
        The caller is responsible for committing the transaction.
        """
        user = await session.scalar(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
        )

        if user is None:
            raise ValueError("User not found.")

        if user.is_verified:
            raise ValueError("Email address is already verified.")

        # Invalidate all previous tokens for this user.
        await session.execute(
            delete(EmailVerificationToken).where(
                EmailVerificationToken.user_id == user_id
            )
        )

        raw_token = secrets.token_urlsafe(32)
        token_hash = EmailVerificationService._hash_token(raw_token)

        expires_at = datetime.now(UTC) + timedelta(
            minutes=settings.email_verification_expire_minutes
        )

        verification_token = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        session.add(verification_token)
        await session.flush()

        return raw_token

    @staticmethod
    async def verify_email_token(
        session: AsyncSession,
        *,
        token: str,
    ) -> bool:
        """
        Verify a token and mark its user as verified.

        Returns False for invalid, expired, or already-used tokens.
        The caller is responsible for committing the transaction.
        """
        if not token or len(token) > 256:
            return False

        token_hash = EmailVerificationService._hash_token(token)

        verification_token = await session.scalar(
            select(EmailVerificationToken)
            .where(EmailVerificationToken.token_hash == token_hash)
            .with_for_update()
        )

        if verification_token is None:
            return False

        now = datetime.now(UTC)

        if verification_token.used_at is not None:
            return False

        if verification_token.expires_at <= now:
            return False

        user = await session.scalar(
            select(User)
            .where(User.id == verification_token.user_id)
            .with_for_update()
        )

        if user is None or not user.is_active:
            return False

        if user.is_verified:
            return False

        verification_token.used_at = now
        user.is_verified = True

        await session.flush()

        return True
