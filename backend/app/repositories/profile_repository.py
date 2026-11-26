from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile


class ProfileRepository:
    @staticmethod
    async def get_by_user_id(
        session: AsyncSession,
        user_id: UUID,
    ) -> Profile | None:
        """Retrieve a student profile by user ID."""

        result = await session.execute(
            select(Profile).where(
                Profile.user_id == user_id
            )
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def create(
        session: AsyncSession,
        *,
        user_id: UUID,
        full_name: str,
    ) -> Profile:
        """Create a student profile."""

        profile = Profile(
            user_id=user_id,
            full_name=full_name,
        )

        session.add(profile)

        await session.flush()

        return profile

    @staticmethod
    async def update(
        session: AsyncSession,
        profile: Profile,
        *,
        full_name: str | None = None,
        university_name: str | None = None,
        course: str | None = None,
        year_of_study: int | None = None,
    ) -> Profile:
        """Update the supplied student profile fields."""

        if full_name is not None:
            profile.full_name = full_name

        if university_name is not None:
            profile.university_name = university_name

        if course is not None:
            profile.course = course

        if year_of_study is not None:
            profile.year_of_study = year_of_study

        await session.flush()
        await session.refresh(profile)

        return profile