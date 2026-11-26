from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.consent import Consent, ConsentType


class ConsentRepository:
    @staticmethod
    async def get_latest(
        session: AsyncSession,
        *,
        user_id: UUID,
        consent_type: ConsentType,
    ) -> Consent | None:
        """Return the latest consent decision for a user and consent type."""

        result = await session.execute(
            select(Consent)
            .where(
                Consent.user_id == user_id,
                Consent.consent_type == consent_type,
            )
            .order_by(desc(Consent.created_at))
            .limit(1)
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def get_current(
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[Consent]:
        """Return the latest decision for every consent type."""

        result = await session.execute(
            select(Consent)
            .where(Consent.user_id == user_id)
            .order_by(
                Consent.consent_type,
                desc(Consent.created_at),
            )
        )

        records = result.scalars().all()

        latest: dict[ConsentType, Consent] = {}

        for record in records:
            if record.consent_type not in latest:
                latest[record.consent_type] = record

        return list(latest.values())

    @staticmethod
    async def create(
        session: AsyncSession,
        *,
        user_id: UUID,
        consent_type: ConsentType,
        is_granted: bool,
        policy_version: str,
        granted_at,
        revoked_at,
    ) -> Consent:
        """Create an immutable consent decision record."""

        consent = Consent(
            user_id=user_id,
            consent_type=consent_type,
            is_granted=is_granted,
            policy_version=policy_version,
            granted_at=granted_at,
            revoked_at=revoked_at,
        )

        session.add(consent)

        await session.flush()
        await session.refresh(consent)

        return consent