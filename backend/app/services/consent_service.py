from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.consent import CONSENT_POLICY_VERSION
from app.repositories.consent_repository import ConsentRepository
from app.schemas.consent import ConsentType


class ConsentService:
    @staticmethod
    async def get_current_consents(
        session: AsyncSession,
        *,
        user_id: UUID,
    ):
        """Return the current consent state of the authenticated user."""

        return await ConsentRepository.get_current(
            session,
            user_id=user_id,
        )

    @staticmethod
    async def grant_consent(
        session: AsyncSession,
        *,
        user_id: UUID,
        consent_type: ConsentType,
    ):
        """Create a new consent-granted decision."""

        now = datetime.now(UTC)

        consent = await ConsentRepository.create(
            session,
            user_id=user_id,
            consent_type=consent_type,
            is_granted=True,
            policy_version=CONSENT_POLICY_VERSION,
            granted_at=now,
            revoked_at=None,
        )

        await session.commit()

        return consent

    @staticmethod
    async def revoke_consent(
        session: AsyncSession,
        *,
        user_id: UUID,
        consent_type: ConsentType,
    ):
        """Create a new consent-revoked decision."""

        now = datetime.now(UTC)

        consent = await ConsentRepository.create(
            session,
            user_id=user_id,
            consent_type=consent_type,
            is_granted=False,
            policy_version=CONSENT_POLICY_VERSION,
            granted_at=None,
            revoked_at=now,
        )

        await session.commit()

        return consent