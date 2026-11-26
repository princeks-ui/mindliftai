from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileUpdateRequest


class ProfileNotFoundError(Exception):
    """Raised when a requested student profile does not exist."""


class ProfileService:
    @staticmethod
    async def get_profile(
        session: AsyncSession,
        *,
        user_id: UUID,
    ):
        """Return the profile belonging to the authenticated user."""

        profile = await ProfileRepository.get_by_user_id(
            session,
            user_id,
        )

        if profile is None:
            raise ProfileNotFoundError(
                "Student profile was not found."
            )

        return profile

    @staticmethod
    async def update_profile(
        session: AsyncSession,
        *,
        user_id: UUID,
        data: ProfileUpdateRequest,
    ):
        """Update the authenticated user's profile."""

        profile = await ProfileRepository.get_by_user_id(
            session,
            user_id,
        )

        if profile is None:
            raise ProfileNotFoundError(
                "Student profile was not found."
            )

        update_data = data.model_dump(
            exclude_unset=True,
        )

        if not update_data:
            return profile

        profile = await ProfileRepository.update(
            session,
            profile,
            **update_data,
        )

        await session.commit()
        await session.refresh(profile)

        return profile