from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import User


class UserRepository:
    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        user_id: UUID,
    ) -> User | None:
        """
        Retrieve a user by ID with the associated profile eagerly loaded.
        """

        result = await session.execute(
            select(User)
            .options(
                selectinload(User.profile),
            )
            .where(User.id == user_id)
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(
        session: AsyncSession,
        email: str,
    ) -> User | None:
        """
        Retrieve a user by email.
        """

        result = await session.execute(
            select(User).where(User.email == email)
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def create(
        session: AsyncSession,
        *,
        email: str,
        password_hash: str,
    ) -> User:
        """
        Create a new user account.
        """

        user = User(
            email=email,
            password_hash=password_hash,
        )

        session.add(user)

        await session.flush()
        await session.refresh(user)

        return user