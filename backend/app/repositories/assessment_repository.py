from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assessment import Assessment, AssessmentStatus


class AssessmentRepository:
    """Database operations for student wellness assessments."""

    @staticmethod
    async def create(
        session: AsyncSession,
        *,
        user_id: UUID,
        assessment_type: str,
    ) -> Assessment:
        """Create a new in-progress assessment."""

        assessment = Assessment(
            user_id=user_id,
            assessment_type=assessment_type,
            status=AssessmentStatus.IN_PROGRESS,
        )

        session.add(assessment)
        await session.flush()
        await session.refresh(assessment)

        return assessment

    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        *,
        assessment_id: UUID,
        user_id: UUID,
    ) -> Assessment | None:
        """Retrieve an assessment belonging to the specified user."""

        result = await session.execute(
            select(Assessment).where(
                Assessment.id == assessment_id,
                Assessment.user_id == user_id,
            )
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def list_by_user(
        session: AsyncSession,
        *,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[Assessment], int]:
        """Return a user's assessments and total count."""

        count_result = await session.execute(
            select(func.count())
            .select_from(Assessment)
            .where(Assessment.user_id == user_id)
        )
        total = count_result.scalar_one()

        result = await session.execute(
            select(Assessment)
            .where(Assessment.user_id == user_id)
            .order_by(Assessment.created_at.desc(), Assessment.id.desc())
            .limit(limit)
            .offset(offset)
        )

        return list(result.scalars().all()), total